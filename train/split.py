"""Split by English line, not by row or by text.

Every catalogue line exists in 8 languages and, after augmentation, in many option sets. A fifth of
the generated English lines is held out with all their translations, before augmenting, the same
fifth at every stage. Holding out
per language (as up to v14) left every held-out line's translations in training: the held-out scores
were inflated. Hand-written lines are never held out; there are too few of them to spare, and play
(data/play-eval.jsonl) is where the real measure is.

python split.py <pool> <train out> <eval out> <variants per row>
"""
import json
import random
import sys
import zlib

from build_data import CATEGORY_SHAPED, category_options

MASSIVE_EVAL_ROWS = 2000


def held_out(source):
    """Whether an English line is held out: a fifth of them, by its own text, so every stage's pool
    (skills, gate, router) holds out the same lines. benchmark.py scores the router on the skills
    model's held-out lines; chosen per pool, most of those were in the router's training."""
    return zlib.crc32(source.encode()) % 5 == 0


def hold_out(catalogue):
    """(train rows, held-out rows): the held-out generated English lines, every language of each.

    A held-out row whose text training also has (translation collapses different lines onto one
    string) is not scored: it would be memorised, not read.
    """
    missing = [row for row in catalogue if row.get("source") is None]
    if missing:
        raise ValueError(f"{len(missing)} rows have no English source: rebuild the pool with build_data.py")
    train = [row for row in catalogue if row["written"] or not held_out(row["source"])]
    trained_texts = {row["text"] for row in train}
    scored = [row for row in catalogue
              if not row["written"] and held_out(row["source"]) and row["text"] not in trained_texts]
    return train, scored


def hold_out_massive(massive, rng):
    """(train rows, held-out rows) of MASSIVE: 10% capped at MASSIVE_EVAL_ROWS, by distinct text."""
    if not massive:
        return [], []
    target = min(MASSIVE_EVAL_ROWS, max(1, len(massive) // 10))
    by_text = {}
    for row in massive:
        by_text.setdefault(row["text"], []).append(row)
    keys = sorted(by_text)
    rng.shuffle(keys)
    held, count = set(), 0
    for key in keys:
        if count >= target:
            break
        held.add(key)
        count += len(by_text[key])
    return ([row for key in keys if key not in held for row in by_text[key]],
            [row for key in keys if key in held for row in by_text[key]])


def main(pool, train_out, eval_out, variants):
    rows = [json.loads(line) for line in open(pool, encoding="utf-8")]
    descriptions = {}
    for row in rows:
        descriptions.update(row["options"])
    skills = sorted(label for label in descriptions if not label.startswith("massive:"))
    everything = sorted(descriptions)
    rng = random.Random(1)

    catalogue = [row for row in rows if not row["label"].startswith("massive:")]
    massive = [row for row in rows if row["label"].startswith("massive:")]
    train_rows, eval_rows = hold_out(catalogue)
    held_lines = len({row["source"] for row in eval_rows})
    massive_train, massive_eval = hold_out_massive(massive, rng)
    train_rows += massive_train
    eval_rows += massive_eval

    def variants_of(row):
        out = [row]
        for _ in range(variants):
            if row["label"] in skills and rng.random() < CATEGORY_SHAPED:
                # The shape the mod actually shows: one category's skills and "nothing".
                chosen = category_options(row["label"], rng, row.get("tempts"))
            else:
                pool_for_row = skills if rng.random() < 0.75 else everything
                distractors = [option for option in pool_for_row if option != row["label"]]
                rng.shuffle(distractors)
                chosen = distractors[:rng.randint(2, 7)] + [row["label"]]
                rng.shuffle(chosen)
            out.append({"text": row["text"], "locale": row["locale"],
                        "options": {name: descriptions[name] for name in chosen}, "label": row["label"]})
        return out

    with open(train_out, "w", encoding="utf-8") as handle:
        for row in train_rows:
            for item in (variants_of(row) if not row["label"].startswith("massive:") else [row]):
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    with open(eval_out, "w", encoding="utf-8") as handle:
        for row in eval_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    leaked = {row["text"] for row in train_rows} & {row["text"] for row in eval_rows}
    print("train rows", sum(1 for _ in open(train_out, encoding="utf-8")),
          "| eval rows", len(eval_rows),
          "| held-out English lines", held_lines,
          "| leaked texts", len(leaked))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
