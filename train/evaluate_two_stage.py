"""Score the two-stage pipeline: category first, then the skill within it.

Compares three ways of answering the same 75 real chat lines — every skill at once (what the mod
does today), a perfect category first (the ceiling), and the real coarse model first (what we could
actually ship).
"""
import argparse
import json

import numpy as np
import onnxruntime
from laya.common import build_sequence
from transformers import AutoTokenizer

from build_gate_data import CRITERIA, OF_SKILL
from catalogue import SKILLS
from evaluate_play import HEAD_MAX_LEN, MAX_LEN, OFFERED, run

COARSE_LEN, COARSE_HEAD, COARSE_SLOTS = 160, 80, 4
CATEGORIES = sorted({category for category in OF_SKILL.values()})
SKILLS_OF = {category: [skill for skill, owner in OF_SKILL.items() if owner == category
                        and skill in OFFERED] for category in CATEGORIES}


def choose(session, tokenizer, text, options, criteria, max_len, head_len, slots):
    question = {"t": "choice", "ins": "What is the player asking for?", "crit": criteria}
    ids, markers = build_sequence(tokenizer, text, question, max_len=max_len, head_max_len=head_len)
    input_ids = np.full((1, max_len), tokenizer.pad_token_id, dtype=np.int64)
    attention = np.zeros((1, max_len), dtype=np.int64)
    input_ids[0, : len(ids)] = ids
    attention[0, : len(ids)] = 1
    marker_pos = np.zeros((1, slots), dtype=np.int64)
    marker_mask = np.zeros((1, slots), dtype=bool)
    marker_pos[0, : len(markers)] = markers
    marker_mask[0, : len(markers)] = True
    logits = session.run(None, {"input_ids": input_ids, "attention_mask": attention,
                                "marker_pos": marker_pos, "marker_mask": marker_mask})[0][0]
    return options[int(np.argmax(logits[:len(options)]))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skills", required=True)
    parser.add_argument("--coarse", required=True)
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small")
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.encoder)
    skills = onnxruntime.InferenceSession(args.skills, providers=["CPUExecutionProvider"])
    coarse = onnxruntime.InferenceSession(args.coarse, providers=["CPUExecutionProvider"])
    rows = [json.loads(line) for line in open(args.set, encoding="utf-8") if line.strip()]
    rows = [row for row in rows if not row["arguable"]]

    flat = staged = 0
    wrong = []
    coarse_right = 0
    for row in rows:
        expected = row["expected"]
        everything = choose(skills, tokenizer, row["text"], OFFERED,
                            {name: SKILLS[name][0] for name in OFFERED},
                            MAX_LEN, HEAD_MAX_LEN, 16)
        category = choose(coarse, tokenizer, row["text"], sorted(CRITERIA), CRITERIA,
                          COARSE_LEN, COARSE_HEAD, COARSE_SLOTS)
        wanted_category = OF_SKILL.get(expected, "TALKING")
        coarse_right += category == wanted_category
        if category in ("TALKING", "ELSEWHERE"):
            guess = "NONE"
        else:
            options = SKILLS_OF[category] + ["NONE"]
            guess = choose(skills, tokenizer, row["text"], options,
                           {name: SKILLS[name][0] for name in options}, MAX_LEN, HEAD_MAX_LEN, 16)
        flat += everything == expected
        staged += guess == expected
        if guess != expected:
            wrong.append((row["expected"], category, guess, row["text"]))

    print(f"every skill at once   {flat}/{len(rows)} = {flat / len(rows):.3f}")
    print(f"category first        {staged}/{len(rows)} = {staged / len(rows):.3f}")
    print(f"category correct      {coarse_right}/{len(rows)} = {coarse_right / len(rows):.3f}")
    print("\nstill wrong:")
    for expected, category, guess, text in wrong:
        print(f"  {expected:11} via {category:9} -> {guess:11} | {text[:58]}")


if __name__ == "__main__":
    main()
