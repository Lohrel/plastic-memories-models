"""What a perfect coarse stage would be worth, measured before building one.

Each line is scored twice: once with every skill offered, as the mod does today, and once with only
the options of the category it belongs to. The gap is the most a two-stage design could win, since
no real first stage is perfect.
"""
import argparse
import json

import numpy as np
import onnxruntime
from laya.common import build_sequence
from transformers import AutoTokenizer

from catalogue import SKILLS
from evaluate_play import HEAD_MAX_LEN, MAX_LEN, OFFERED, run

CATEGORIES = {
    "LABOUR": ["GIVE_FOOD", "COOK", "CHOP", "FISH"],
    "PRESENCE": ["FOLLOW", "WAIT", "FACE_PLAYER", "SIT"],
    "SOCIAL": ["WAVE", "HUG", "KISS", "DANCE", "PUNCH_PLAYER", "SHOW_MOOD"],
}
OF = {skill: name for name, skills in CATEGORIES.items() for skill in skills}


def score(session, tokenizer, text, options):
    question = {"t": "choice", "ins": "What is the player asking for?",
                "crit": {name: SKILLS[name][0] for name in options}}
    ids, markers = build_sequence(tokenizer, text, question, max_len=MAX_LEN, head_max_len=HEAD_MAX_LEN)
    logits = run(session, ids, markers, len(options), tokenizer.pad_token_id)
    return options[int(np.argmax(logits))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small")
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.encoder)
    session = onnxruntime.InferenceSession(args.model, providers=["CPUExecutionProvider"])
    rows = [json.loads(line) for line in open(args.set, encoding="utf-8") if line.strip()]
    rows = [row for row in rows if not row["arguable"]]

    flat = narrowed = 0
    fixed, broken = [], []
    for row in rows:
        expected = row["expected"]
        everything = score(session, tokenizer, row["text"], OFFERED)
        category = OF.get(expected)
        options = (CATEGORIES[category] + ["NONE"]) if category else ["NONE"] + CATEGORIES["LABOUR"][:1]
        narrow = score(session, tokenizer, row["text"], options)
        flat += everything == expected
        narrowed += narrow == expected
        if everything != expected and narrow == expected:
            fixed.append(row["text"])
        if everything == expected and narrow != expected:
            broken.append(row["text"])

    print(f"every skill offered   {flat}/{len(rows)} = {flat / len(rows):.3f}")
    print(f"right category only   {narrowed}/{len(rows)} = {narrowed / len(rows):.3f}  (a perfect first stage)")
    for text in fixed:
        print("  fixed  |", text[:70])
    for text in broken:
        print("  broke  |", text[:70])


if __name__ == "__main__":
    main()
