"""Split by phrasing, not by row.

Every catalogue phrasing exists in 8 languages and, after augmentation, in many option sets. If the
split is by row, the same sentence lands in train and test and the score means nothing. So a fifth
of the distinct English phrasings (with all their translations) is held out before augmenting.
"""
import json, random, sys

from build_data import CATEGORY_SHAPED, category_options

pool, train_out, eval_out, variants = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
rows = [json.loads(line) for line in open(pool, encoding="utf-8")]
descriptions = {}
for row in rows:
    descriptions.update(row["options"])
skills = sorted(label for label in descriptions if not label.startswith("massive:"))
everything = sorted(descriptions)
rng = random.Random(1)

# Hold out by distinct text, not by position: translation collapses different English seeds onto
# the same string, so positions do not identify a phrasing. Duplicate texts (MASSIVE repeats
# utterances) always land on the same side, or the eval set is partly memorised.
catalogue = [row for row in rows if not row["label"].startswith("massive:")]
massive = [row for row in rows if row["label"].startswith("massive:")]

by_text = {}
for row in catalogue:
    by_text.setdefault((row["label"], row["text"]), []).append(row)
keys = sorted(by_text)
rng.shuffle(keys)
held = set(keys[:max(1, len(keys) // 5)])

train_rows = [row for key, group in by_text.items() if key not in held for row in group]
eval_rows = [row for key, group in by_text.items() if key in held for row in group]

massive_by_text = {}
for row in massive:
    massive_by_text.setdefault(row["text"], []).append(row)
massive_keys = sorted(massive_by_text)
rng.shuffle(massive_keys)
held_massive, seen = set(), 0
for key in massive_keys:
    if seen >= 2000:
        break
    held_massive.add(key)
    seen += len(massive_by_text[key])
eval_rows += [row for key in held_massive for row in massive_by_text[key]]
train_rows += [row for key, group in massive_by_text.items() if key not in held_massive for row in group]

def variants_of(row):
    out = [row]
    for _ in range(variants):
        if row["label"] in skills and rng.random() < CATEGORY_SHAPED:
            # The shape the mod actually shows: one category's skills and "nothing".
            chosen = category_options(row["label"], rng, row.get("tempts"))
            out.append({"text": row["text"], "locale": row["locale"],
                        "options": {name: descriptions[name] for name in chosen}, "label": row["label"]})
            continue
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
overlap = {(r["label"], r["text"]) for r in train_rows} & {(r["label"], r["text"]) for r in eval_rows}
print("train rows", sum(1 for _ in open(train_out, encoding="utf-8")),
      "| eval rows", len(eval_rows),
      "| held-out phrasings", len(held),
      "| leaked texts", len(overlap))
