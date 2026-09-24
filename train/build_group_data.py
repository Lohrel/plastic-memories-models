"""Build the group stage's training pool: stage 2 of the cascade (ADR 014).

Given that the category is known, which group within it: food or gathering, going places or resting.
"Nothing" sits beside the groups, so a line that reached this stage by mistake has a way out.

    python build_group_data.py --pool ../data/pool.jsonl --out ../data/group-pool.jsonl
"""
import argparse
import json
import random

import taxonomy
from catalogue import SKILLS

NOTHING = {"NONE": SKILLS["NONE"][0]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pool", default="../data/pool.jsonl")
    parser.add_argument("--out", default="../data/group-pool.jsonl")
    parser.add_argument("--nothing-share", type=float, default=0.25,
                        help="how many talk and beyond rows to mix in as 'nothing', relative to requests")
    args = parser.parse_args()
    rng = random.Random(0)

    requests, nothing = [], []
    with open(args.pool, encoding="utf-8") as source:
        for line in source:
            row = json.loads(line)
            label = row.get("origin", row["label"])
            if label.startswith("massive:"):
                continue
            if label in taxonomy.GROUP_OF:
                requests.append((row, taxonomy.category_of(label), taxonomy.GROUP_OF[label]))
            else:
                nothing.append((row, rng.choice(sorted(g for g in taxonomy.CATEGORIES if taxonomy.groups_in(g))), "NONE"))
    rng.shuffle(nothing)
    nothing = nothing[:int(len(requests) * args.nothing_share)]
    # A group with two skills has fewer phrasings than one with five, and the model would learn to
    # favour big groups. Small groups are repeated up to the size of the biggest, at most three times.
    per_group = {}
    for item in requests:
        per_group.setdefault(item[2], []).append(item)
    biggest = max(len(items) for items in per_group.values())
    requests = [item for items in per_group.values()
                for item in items * min(3, max(1, round(biggest / len(items))))]

    counts = {}
    with open(args.out, "w", encoding="utf-8") as out:
        for row, category, label in requests + nothing:
            options = dict(taxonomy.group_criteria(category), **NOTHING)
            names = list(options)
            rng.shuffle(names)
            counts[label] = counts.get(label, 0) + 1
            out.write(json.dumps({"text": row["text"], "locale": row["locale"], "label": label,
                                  "options": {name: options[name] for name in names}},
                                 ensure_ascii=False) + "\n")
    total = sum(counts.values())
    print(f"wrote {args.out}: {total} rows")
    for name, count in sorted(counts.items(), key=lambda item: -item[1]):
        print(f"  {name:<11} {count:>7}")


if __name__ == "__main__":
    main()
