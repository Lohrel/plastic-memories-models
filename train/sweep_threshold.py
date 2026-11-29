"""Find the acting threshold from data instead of guessing it.

The mod only acts when the reading is clear: the chosen skill must be the likeliest by some margin
and hold some share of the probability. Those two numbers were picked by hand. With real chat lines
to score against, they can be chosen properly, and the trade is visible: raise the bar and the NPC
stops interrupting conversations, lower it and she stops missing requests.

    python sweep_threshold.py --model ../checkpoints/clean-56m-v8/model-int8.onnx
"""
import argparse
import json

import numpy as np
import onnxruntime
from laya.common import build_sequence
from transformers import AutoTokenizer

from catalogue import SKILLS
from evaluate_play import HEAD_MAX_LEN, MAX_LEN, OFFERED, SLOTS, run

PROBABILITIES = [0.5, 0.8, 0.85, 0.9, 0.95, 0.98]
MARGINS = [0.15]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small")
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.encoder)
    session = onnxruntime.InferenceSession(args.model, providers=["CPUExecutionProvider"])
    question = {"t": "choice", "ins": "What is the player asking for?",
                "crit": {name: SKILLS[name][0] for name in OFFERED}}

    rows = [json.loads(line) for line in open(args.set, encoding="utf-8") if line.strip()]
    rows = [row for row in rows if not row["arguable"]]
    # Score every line once; the thresholds only change how the same numbers are read.
    scored = []
    for row in rows:
        ids, markers = build_sequence(tokenizer, row["text"], question,
                                      max_len=MAX_LEN, head_max_len=HEAD_MAX_LEN)
        logits = run(session, ids, markers, len(OFFERED), tokenizer.pad_token_id)
        exponentials = np.exp(logits - logits.max())
        probabilities = exponentials / exponentials.sum()
        order = np.argsort(probabilities)[::-1]
        scored.append((row["expected"], OFFERED[order[0]], float(probabilities[order[0]]),
                       float(probabilities[order[0]] - probabilities[order[1]])))

    print(f"{'min p':>6} {'margin':>7} {'overall':>8} {'request':>8} {'talk':>6}")
    for minimum in PROBABILITIES:
        for margin in MARGINS:
            right = request_right = talk_right = requests = talks = 0
            for expected, best, probability, gap in scored:
                acted = best != "NONE" and probability >= minimum and gap >= margin
                guess = best if acted else "NONE"
                if expected == "NONE":
                    talks += 1
                    talk_right += guess == "NONE"
                else:
                    requests += 1
                    request_right += guess == expected
                right += guess == expected
            print(f"{minimum:>6.2f} {margin:>7.2f} {right / len(scored):>8.3f} "
                  f"{request_right / requests:>8.3f} {talk_right / talks:>6.3f}")


if __name__ == "__main__":
    main()
