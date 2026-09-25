"""Experiment: one routing stage straight to the group (ADR 014 alternative).

Instead of category then group, a single choice among the 12 groups plus TALKING and BEYOND. Built
from the same pool as the category stage, so it gets that stage's amount of data.

    python build_route_data.py --pool ../data/pool-cascade.jsonl --out ../data/route-pool.jsonl
"""
import argparse
import json
import random

import taxonomy
from build_gate_data import TALKING_PREFIXES

ROUTES = dict({group: description for group, (_, description) in taxonomy.GROUPS.items()},
              TALKING=taxonomy.CATEGORIES["TALKING"], BEYOND=taxonomy.CATEGORIES["BEYOND"])


def route_of(row):
    label = row.get("origin", row["label"])
    if label.startswith("massive:"):
        return "TALKING" if label[len("massive:"):].startswith(TALKING_PREFIXES) else None
    if label == "NONE":
        return "TALKING"
    if label == taxonomy.BEYOND:
        return "BEYOND"
    return taxonomy.GROUP_OF[label]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pool", default="../data/pool-cascade.jsonl")
    parser.add_argument("--out", default="../data/route-pool.jsonl")
    parser.add_argument("--repeat", type=int, default=5)
    args = parser.parse_args()
    rng = random.Random(0)
    counts = {}
    with open(args.pool, encoding="utf-8") as source, open(args.out, "w", encoding="utf-8") as out:
        for line in source:
            row = json.loads(line)
            route = route_of(row)
            if route is None:
                continue
            # As in the gate's pool: our own talk counts as much as our requests; MASSIVE only fills in.
            for _ in range(1 if row["label"].startswith("massive:") else args.repeat):
                names = list(ROUTES)
                rng.shuffle(names)
                counts[route] = counts.get(route, 0) + 1
                out.write(json.dumps({"text": row["text"], "locale": row["locale"], "source": row["source"],
                                      "written": row["written"], "label": route,
                                      "options": {name: ROUTES[name] for name in names}},
                                     ensure_ascii=False) + "\n")
    print(f"wrote {args.out}: {sum(counts.values())} rows")


if __name__ == "__main__":
    main()
