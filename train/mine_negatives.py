"""Find which group each "nothing asked" line tempts, for hard-negative training.

A line that asks nothing is only hard when a skill looks like the answer: "I'll wash up in the river"
is nothing next to BATH, trivially nothing next to COOK. The skills model learns the difference only
if it sees such a line beside the group it is drawn to, so this asks a trained router which group
that is, and build_data puts it among the line's options (CLM's hard negatives, 2026-09-25 study).

    python mine_negatives.py --route ../route-v4/model-int8.onnx --out ../data/tempts.json
"""
import argparse
import json

import onnxruntime
from transformers import AutoTokenizer

import taxonomy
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
        tempts[text] = next(group for group, _ in ranked if group in taxonomy.GROUPS)
    with open(args.out, "w", encoding="utf-8") as out:
        json.dump(tempts, out, ensure_ascii=False, indent=0)
    counts = {}
    for group in tempts.values():
        counts[group] = counts.get(group, 0) + 1
    print(f"wrote {args.out}: {len(tempts)} lines;", dict(sorted(counts.items(), key=lambda item: -item[1])))


if __name__ == "__main__":
    main()
