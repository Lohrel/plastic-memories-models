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

import taxonomy
from catalogue import BEYOND, SKILLS

# Measured first; the rest of MASSIVE's 51 locales still benefit from the shared vocabulary.
LOCALES = ["en", "pt", "es", "fr", "de", "ru", "zh-CN", "ja"]
# NLLB codes for translating our English seeds into the same languages.
NLLB = {"pt": "por_Latn", "es": "spa_Latn", "fr": "fra_Latn", "de": "deu_Latn",
        "ru": "rus_Cyrl", "zh-CN": "zho_Hans", "ja": "jpn_Jpan"}
MIN_OPTIONS, MAX_OPTIONS = 3, 16
# In the mod the skill model is only ever shown one group's skills and "nothing" (ADR 014), because
# the first two stages have already chosen. That is where the hard confusions live (stop or wait,
# sit or watch the sky, hand over food or eat it), so most of the pool (70%, up from half in v16)
# is shaped exactly like it.
CATEGORY_SHAPED = 0.7
# The group each line that asks nothing is drawn to (mine_negatives.py), by text; translations are
# added as they are made, so a line keeps its hard negatives in every language.
TEMPTS = {}


def category_options(label, rng, tempts=None):
    """The options the mod would show once the cascade has picked this label's group.

    A line that asks nothing is shown beside the group it tempts (mine_negatives.py), where one is
    known: "I'll wash up" next to BATH is the lesson, next to COOK it is none.
    """
    group = taxonomy.GROUP_OF.get(label) or tempts or rng.choice(sorted(taxonomy.GROUPS))
    chosen = sorted(set(taxonomy.skills_in(group)) | {"NONE", label})
    rng.shuffle(chosen)
    return chosen


def massive_examples(limit_per_locale):
    """Utterances with their intent, as (text, locale, label, description)."""
    from datasets import load_dataset

    # mteb's parquet mirror of MASSIVE; the original loader is a dataset script, which is no
    # longer supported. Same data: utterance, intent name, locale.
    rows = []
    for locale in LOCALES:
        data = load_dataset("mteb/amazon_massive_intent", locale, split="train")
        # The mirror is sorted by intent, so take a shuffled sample or most intents never appear.
        data = data.shuffle(seed=0)
        for row in data.select(range(min(limit_per_locale, len(data)))):
            intent = row["label"]
            rows.append((row["text"], locale, "massive:" + intent, intent.replace("_", " ")))
    return rows


def skill_examples(translate):
    """Our catalogue seeds in English plus, if asked, machine translations of each one."""
    rows = []
    for skill, (description, phrasings) in SKILLS.items():
        for phrasing in phrasings:
            rows.append((phrasing, "en", skill, description))
    # Requests for what she could never do. Labelled BEYOND here for the category stage; the skill
    # model learns them as "nothing", see build().
    for phrasing in BEYOND:
        rows.append((phrasing, "en", taxonomy.BEYOND, SKILLS["NONE"][0]))
    if not translate:
        return rows

    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    name = "facebook/nllb-200-distilled-600M"
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSeq2SeqLM.from_pretrained(name).to("cuda" if torch.cuda.is_available() else "cpu").eval()
    english = [(text, skill, description) for text, locale, skill, description in rows if locale == "en"]
    for locale, code in NLLB.items():
        tok.src_lang = "eng_Latn"
        for start in range(0, len(english), 32):
            batch = english[start:start + 32]
            encoded = tok([text for text, _, _ in batch], return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                generated = model.generate(**encoded, max_new_tokens=48,
                                           forced_bos_token_id=tok.convert_tokens_to_ids(code))
            for (source, skill, description), translated in zip(batch, tok.batch_decode(generated, skip_special_tokens=True)):
                rows.append((translated, locale, skill, description))
                if source in TEMPTS:
                    TEMPTS.setdefault(translated, TEMPTS[source])
        print("translated into", locale, flush=True)
    return rows


def build(rows, out_path, seed=0):
    """Turn labelled utterances into option-matching examples."""
    rng = random.Random(seed)
    descriptions = {label: description for _, _, label, description in rows if label != taxonomy.BEYOND}
    labels = sorted(descriptions)
    skill_labels = [label for label in labels if not label.startswith("massive:")]

    with open(out_path, "w", encoding="utf-8") as out:
        for text, locale, label, _ in rows:
            origin = label
            if label == taxonomy.BEYOND:
                # Whatever group a request like this reaches by mistake, the answer there is nothing.
                label = "NONE"
            tempts = TEMPTS.get(text) if label == "NONE" else None
            if not label.startswith("massive:") and (origin == taxonomy.BEYOND or rng.random() < CATEGORY_SHAPED):
                chosen = category_options(label, rng, tempts)
                out.write(json.dumps({
                    "text": text,
                    "locale": locale,
                    "options": {option: descriptions[option] for option in chosen},
                    "label": label,
                    "origin": origin,
                    "tempts": tempts,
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
            }, ensure_ascii=False) + "\n")
    print("wrote", out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--massive-per-locale", type=int, default=4000)
    parser.add_argument("--no-translate", action="store_true")
    parser.add_argument("--out", default="data/pool.jsonl")
    parser.add_argument("--tempts", help="mine_negatives.py's output: talk lines shown beside the group they tempt")
    args = parser.parse_args()
    if args.tempts:
        with open(args.tempts, encoding="utf-8") as mined:
            TEMPTS.update(json.load(mined))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    rows = skill_examples(not args.no_translate)
    print("catalogue rows", len(rows), flush=True)
    if args.massive_per_locale:
        rows += massive_examples(args.massive_per_locale)
    print("total rows", len(rows), flush=True)
    build(rows, args.out)
