"""Build the training pool for the student decision model.

Two sources, both free:

* MASSIVE (Amazon, CC-BY-4.0): ~1M real utterances in 51 languages labelled with 60 intents. This
  is the same shape as our task -- read an utterance, pick the described option that matches -- so
  it teaches the student to match against *any* option text, in many languages. That is what lets
  us add a skill later without retraining.
* Our own catalogue (docs/SKILLS.md): seed phrasings in English, machine-translated into the
  languages we care about, so the model knows Minecraft requests specifically.

Every example is (text, a set of described options, which option is right). Option sets are
sampled per example, so the student never learns a fixed label order.
"""
import argparse
import json
import random
from pathlib import Path

import dialogues_pt
import roleplay
import taxonomy
import translate
from catalogue import BEYOND, SKILLS

# Measured first; the rest of MASSIVE's 51 locales still benefit from the shared vocabulary.
LOCALES = ["en", "pt", "es", "fr", "de", "ru", "zh-CN", "ja"]
# NLLB codes for translating our English seeds into the same languages.
NLLB = {"pt": "por_Latn", "es": "spa_Latn", "fr": "fra_Latn", "de": "deu_Latn",
        "ru": "rus_Cyrl", "zh-CN": "zho_Hans", "ja": "jpn_Jpan"}
MIN_OPTIONS, MAX_OPTIONS = 3, 16
# In the mod the skill model is only ever shown one group's skills and "nothing" (ADR 014), because
# the first two stages have already chosen. That is where the hard confusions live (stop or wait,
# sit or watch the sky, hand over food or eat it), so most of the pool (70%, up from half in v15)
# is shaped exactly like it.
CATEGORY_SHAPED = 0.7
# The group each line that asks nothing is drawn to (mine_negatives.py), by text; translations are
# added as they are made, so a line keeps its hard negatives in every language.
TEMPTS = {}
# Below this the router was not drawn at all: 75% of talk lines' "tempting" groups were near-zero
# argmaxes (review, 2026-09-25), and repeating those in every variant only lost variety.
TEMPTED_FLOOR = 0.05
# A mining older than the lines covers fewer of them; below this share it is out of date.
TEMPTS_COVERAGE = 0.95
# How often a tempted line is shown beside its tempting group; otherwise a random one, so it still
# learns that "nothing" holds beside every group.
TEMPTED_SHARE = 0.7
# How often a request is shown beside the group it is confused with, as well as its own: the mod offers
# two groups when the router is unsure (below 0.6), and the skills model has to choose right among both.
SECOND_GROUP_SHARE = 0.3


def load_tempts(mined, lines):
    """The tempting group of each line the router was really drawn by, from mine_negatives.py's output.

    @param lines the "nothing asked" and beyond-her lines as they are now, to check the mining covers them
    """
    covered = sum(1 for line in lines if line in mined)
    if covered < TEMPTS_COVERAGE * len(lines):
        raise ValueError(f"the mined negatives cover {covered} of {len(lines)} lines: mine them again")
    return {text: found["group"] for text, found in mined.items() if found["p"] >= TEMPTED_FLOOR}


def category_options(label, rng, tempts=None):
    """The options the mod would show once the cascade has picked this label's group.

    A line that asks nothing is shown beside the group it tempts (mine_negatives.py) most of the time,
    where one is known: "I'll wash up" next to BATH is the lesson, next to COOK it is none. A request is
    shown beside its own group, and sometimes also the group it is confused with.
    """
    group = taxonomy.GROUP_OF.get(label)
    if group is None:
        groups = [tempts if tempts and rng.random() < TEMPTED_SHARE else rng.choice(sorted(taxonomy.GROUPS))]
    else:
        groups = [group]
        if tempts and tempts != group and rng.random() < SECOND_GROUP_SHARE:
            groups.append(tempts)
    chosen = sorted({skill for shown in groups for skill in taxonomy.skills_in(shown)} | {"NONE", label})
    rng.shuffle(chosen)
    return chosen


def massive_examples(limit_per_locale, locales=LOCALES):
    """Utterances with their intent, shaped as skill_examples' rows; each is its own source."""
    from datasets import load_dataset

    # mteb's parquet mirror of MASSIVE; the original loader is a dataset script, which is no
    # longer supported. Same data: utterance, intent name, locale.
    rows = []
    for locale in locales:
        data = load_dataset("mteb/amazon_massive_intent", locale, split="train")
        # The mirror is sorted by intent, so take a shuffled sample or most intents never appear.
        data = data.shuffle(seed=0)
        for row in data.select(range(min(limit_per_locale, len(data)))):
            intent = row["label"]
            rows.append((row["text"], locale, "massive:" + intent, intent.replace("_", " "), row["text"], False))
    return rows


def skill_examples(with_translations, locales=LOCALES):
    """Our catalogue lines in English plus, if asked, machine translations of each one, as
    (text, locale, label, description, English source, whether a person wrote it)."""
    written = roleplay.written_lines()
    english = [(phrasing, skill, description) for skill, (description, phrasings) in SKILLS.items()
               for phrasing in phrasings]
    # Requests for what she could never do. Labelled BEYOND here for the category stage; the skill
    # model learns them as "nothing", see build().
    english += [(phrasing, taxonomy.BEYOND, SKILLS["NONE"][0]) for phrasing in BEYOND]
    rows = [(text, "en", label, description, text, text in written) for text, label, description in english]
    # Written in Portuguese already: added as it is, never translated, when Portuguese is included.
    if "pt" in locales:
        native = [(line, skill) for skill, lines in dialogues_pt.PT.items() for line in lines]
        native += [(line, "NONE") for line in dialogues_pt.PT_TALK]
        native += [(line, taxonomy.BEYOND) for line in dialogues_pt.PT_BEYOND]
        rows += [(line, "pt", label, SKILLS["NONE" if label == taxonomy.BEYOND else label][0], line, True)
                 for line, label in native]
    targets = [(locale, NLLB[locale]) for locale in locales if locale in NLLB]
    if not with_translations or not targets:
        return rows

    into = translate.nllb()
    for locale, code in targets:
        translated = translate.translate_lines([text for text, _, _ in english], locale,
                                               lambda texts: into(texts, code))
        for (source, label, description), text in zip(english, translated):
            if text is None:
                continue
            rows.append((text, locale, label, description, source, source in written))
            if source in TEMPTS:
                TEMPTS.setdefault(text, TEMPTS[source])
        dropped = translated.count(None)
        print(f"translated into {locale}: {len(english) - dropped} kept, {dropped} lost and dropped", flush=True)
    return rows


def build(rows, out_path, seed=0):
    """Turn labelled utterances into option-matching examples."""
    rng = random.Random(seed)
    descriptions = {row[2]: row[3] for row in rows if row[2] != taxonomy.BEYOND}
    labels = sorted(descriptions)
    skill_labels = [label for label in labels if not label.startswith("massive:")]

    with open(out_path, "w", encoding="utf-8") as out:
        for text, locale, label, _, source, written in rows:
            origin = label
            if label == taxonomy.BEYOND:
                # Whatever group a request like this reaches by mistake, the answer there is nothing.
                label = "NONE"
            tempts = TEMPTS.get(text) if not label.startswith("massive:") else None
            if not label.startswith("massive:") and (origin == taxonomy.BEYOND or rng.random() < CATEGORY_SHAPED):
                chosen = category_options(label, rng, tempts)
                out.write(json.dumps({
                    "text": text,
                    "locale": locale,
                    "options": {option: descriptions[option] for option in chosen},
                    "label": label,
                    "origin": origin,
                    "tempts": tempts,
                    "source": source,
                    "written": written,
                }, ensure_ascii=False) + "\n")
                continue
            # Mostly draw distractors from the same family, sometimes mix, so the student sees both
            # "which skill is this" and "this is nothing to do with the options" cases.
            pool = skill_labels if (label in skill_labels and rng.random() < 0.8) else labels
            distractors = [option for option in pool if option != label]
            rng.shuffle(distractors)
            chosen = distractors[:rng.randint(MIN_OPTIONS - 1, MAX_OPTIONS - 1)] + [label]
            rng.shuffle(chosen)
            out.write(json.dumps({
                "text": text,
                "locale": locale,
                "options": {option: descriptions[option] for option in chosen},
                "label": label,
                "origin": origin,
                "tempts": tempts,
                "source": source,
                "written": written,
            }, ensure_ascii=False) + "\n")
    print("wrote", out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--massive-per-locale", type=int, default=4000)
    parser.add_argument("--locales", default=",".join(LOCALES),
                        help="comma-separated locales to include (use 'en' for English-only)")
    parser.add_argument("--no-translate", action="store_true")
    parser.add_argument("--out", default="data/pool.jsonl")
    parser.add_argument("--tempts", help="mine_negatives.py's output: each line shown beside the group it tempts")
    args = parser.parse_args()
    locales = [loc.strip() for loc in args.locales.split(",") if loc.strip()]
    unknown = [loc for loc in locales if loc not in LOCALES]
    if unknown:
        raise ValueError(f"unknown locale(s): {unknown}; expected subset of {LOCALES}")
    if args.tempts:
        with open(args.tempts, encoding="utf-8") as mined:
            lines = [line for _, lines in SKILLS.values() for line in lines] + list(BEYOND)
            TEMPTS.update(load_tempts(json.load(mined), lines))
        print("hard negatives for", len(TEMPTS), "lines", flush=True)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    rows = skill_examples(not args.no_translate, locales=locales)
    print("catalogue rows", len(rows), flush=True)
    if args.massive_per_locale:
        rows += massive_examples(args.massive_per_locale, locales=locales)
    print("total rows", len(rows), flush=True)
    build(rows, args.out)
