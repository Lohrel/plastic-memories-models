"""Score a model against real lines from play, which is the only number that has ever predicted a bug.

The synthetic eval measures whether the model generalises across phrasings generated the same way
it was trained. This measures whether it understands what a player actually typed, using the
options the mod would really have offered.

    python evaluate_play.py --model ../checkpoints/clean-56m-v7/model-int8.onnx
"""
import argparse
import collections
import json

import numpy as np
import onnxruntime
from laya.common import build_sequence
from transformers import AutoTokenizer

from catalogue import SKILLS

MAX_LEN, HEAD_MAX_LEN, SLOTS = 320, 220, 16
INSTRUCTIONS = "What is the player asking for?"
# What the mod offers a well-liked NPC: everything it can run, plus "nothing was asked for".
# Every skill the mod can run, in DecisionOptions' priority order.
IMPLEMENTED = ["GIVE_FOOD", "COOK", "CHOP", "FISH", "FOLLOW", "WAIT", "STOP", "FACE_PLAYER",
               "LOOK_THERE", "SHOW_ME", "WAVE", "SHOW_MOOD", "HUG", "SIT", "DANCE", "KISS",
               "PUNCH_PLAYER", "SHARE_MEAL", "WATCH_SKY", "PET_ANIMAL", "BATH"]
# A single-stage engine has fifteen slots and "nothing", so the end of the order misses out.
OFFERED = IMPLEMENTED[:15] + ["NONE"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small")
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.encoder)
    session = onnxruntime.InferenceSession(args.model, providers=["CPUExecutionProvider"])
    options = {name: SKILLS[name][0] for name in OFFERED}
    question = {"t": "choice", "ins": INSTRUCTIONS, "crit": options}

    rows = [json.loads(line) for line in open(args.set, encoding="utf-8")]
    right, counted = 0, 0
    unseen_right, unseen_counted = 0, 0
    wrong = []
    by_kind = collections.Counter()
    kind_total = collections.Counter()
    for row in rows:
        ids, markers = build_sequence(tokenizer, row["text"], question,
                                      max_len=MAX_LEN, head_max_len=HEAD_MAX_LEN)
        logits = run(session, ids, markers, len(OFFERED), tokenizer.pad_token_id)
        guess = OFFERED[int(np.argmax(logits))]
        kind = "talk" if row["expected"] == "NONE" else "request"
        if row["arguable"]:
            continue
        counted += 1
        kind_total[kind] += 1
        unseen = not row.get("seen", False)
        unseen_counted += unseen
        if guess == row["expected"]:
            right += 1
            unseen_right += unseen
            by_kind[kind] += 1
        else:
            wrong.append((row["text"], row["expected"], guess))

    print(f"play set: {right}/{counted} = {right / counted:.3f}")
    # Phrases like "follow me" are the domain's own vocabulary and appear in training; the number
    # that cannot flatter anyone is the one over lines the model has never met.
    print(f"  unseen   {unseen_right}/{unseen_counted} = {unseen_right / unseen_counted:.3f}")
    for kind in ("request", "talk"):
        if kind_total[kind]:
            print(f"  {kind:8} {by_kind[kind]}/{kind_total[kind]} = {by_kind[kind] / kind_total[kind]:.3f}")
    if wrong:
        print("\nmisread:")
        for text, expected, guess in wrong:
            print(f"  {expected:12} read as {guess:12} | {text[:70]}")


def run(session, ids, markers, option_count, pad_id):
    input_ids = np.full((1, MAX_LEN), pad_id, dtype=np.int64)
    attention = np.zeros((1, MAX_LEN), dtype=np.int64)
    input_ids[0, : len(ids)] = ids
    attention[0, : len(ids)] = 1
    marker_pos = np.zeros((1, SLOTS), dtype=np.int64)
    marker_mask = np.zeros((1, SLOTS), dtype=bool)
    marker_pos[0, : len(markers)] = markers
    marker_mask[0, : len(markers)] = True
    return session.run(None, {"input_ids": input_ids, "attention_mask": attention,
                              "marker_pos": marker_pos, "marker_mask": marker_mask})[0][0][:option_count]


if __name__ == "__main__":
    main()
