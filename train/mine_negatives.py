"""Find which group each "nothing asked" line tempts, for hard-negative training.

A line that asks nothing is only hard when a skill looks like the answer: "I'll wash up in the river"
is nothing next to BATH, trivially nothing next to COOK. The skills model learns the difference only
if it sees such a line beside the group it is drawn to, so this asks a trained router which group
that is, with its probability, and build_data puts it among the line's options when the router was
really drawn (build_data.TEMPTED_FLOOR; CLM's hard negatives, 2026-09-25 study).

    python mine_negatives.py --route ../route-v4/model-int8.onnx --out ../data/tempts.json
"""
import argparse
import json

import onnxruntime
from transformers import AutoTokenizer

import taxonomy
from build_data import TEMPTED_FLOOR
from build_route_data import ROUTES
from catalogue import BEYOND, SKILLS
from evaluate_cascade import ROUTE, probabilities


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--route", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    tokenizer = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
    route = onnxruntime.InferenceSession(args.route)
    tempts = {}
    for text in list(SKILLS["NONE"][1]) + list(BEYOND):
        ranked = sorted(probabilities(route, tokenizer, text, ROUTES, ROUTE).items(), key=lambda item: -item[1])
        group, p = next((group, p) for group, p in ranked if group in taxonomy.GROUPS)
        tempts[text] = {"group": group, "p": round(p, 4)}
    with open(args.out, "w", encoding="utf-8") as out:
        json.dump(tempts, out, ensure_ascii=False, indent=0)
    counts = {}
    for found in tempts.values():
        if found["p"] >= TEMPTED_FLOOR:
            counts[found["group"]] = counts.get(found["group"], 0) + 1
    print(f"wrote {args.out}: {len(tempts)} lines, {sum(counts.values())} tempted at {TEMPTED_FLOOR} or more;",
          dict(sorted(counts.items(), key=lambda item: -item[1])))


if __name__ == "__main__":
    main()
