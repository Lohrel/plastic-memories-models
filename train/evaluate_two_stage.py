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

# Frozen: how v2 to v4 grouped skills, so those models can still be scored as a baseline.
CRITERIA = {
    "LABOUR": "the player wants work done: food, cooking, eating together, wood, fishing, fetching things",
    "PRESENCE": "the player wants the villager to come, go somewhere, stay, stop, sit, bathe, or look at something or at them",
    "SOCIAL": "the player wants affection or play: a hug, a kiss, a dance, a greeting, a shove, petting an animal",
    "TALKING": "the player is talking, asking about the world, or saying nothing in particular",
}
OF_SKILL = {
    "COOK": "LABOUR", "GIVE_FOOD": "LABOUR", "CHOP": "LABOUR", "FISH": "LABOUR", "SHARE_MEAL": "LABOUR",
    "FOLLOW": "PRESENCE", "WAIT": "PRESENCE", "FACE_PLAYER": "PRESENCE", "SIT": "PRESENCE", "STOP": "PRESENCE",
    "BATH": "PRESENCE", "LOOK_THERE": "PRESENCE", "WATCH_SKY": "PRESENCE", "SHOW_ME": "PRESENCE",
    "WAVE": "SOCIAL", "HUG": "SOCIAL", "KISS": "SOCIAL", "DANCE": "SOCIAL", "PUNCH_PLAYER": "SOCIAL",
    "SHOW_MOOD": "SOCIAL", "PET_ANIMAL": "SOCIAL",
}
from catalogue import SKILLS
from evaluate_play import HEAD_MAX_LEN, IMPLEMENTED, MAX_LEN, OFFERED, run

# The head is the question and the four category descriptions, which need about 115 tokens whole;
# at 80 they were being cut short. Must match CoarseDecisionEngine in the mod.
COARSE_LEN, COARSE_HEAD, COARSE_SLOTS = 224, 128, 4
# How coarse-v2 and earlier were trained, for scoring them as they are installed.
OLD_COARSE_LEN, OLD_COARSE_HEAD = 160, 80
OLD_CRITERIA = {
    "LABOUR": "the player wants work done: food, cooking, wood, fishing, fetching things",
    "PRESENCE": "the player wants the villager to come, stay, sit, or pay attention to them",
    "SOCIAL": "the player wants affection or play: a hug, a kiss, a dance, a greeting, a shove",
    "TALKING": "the player is talking, asking about the world, or saying nothing in particular",
}
CATEGORIES = sorted({category for category in OF_SKILL.values()})
SKILLS_OF = {category: [skill for skill, owner in OF_SKILL.items() if owner == category
                        and skill in IMPLEMENTED] for category in CATEGORIES}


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


def category_of(coarse, tokenizer, text, old_coarse=False):
    criteria = OLD_CRITERIA if old_coarse else CRITERIA
    return choose(coarse, tokenizer, text, sorted(criteria), criteria,
                  OLD_COARSE_LEN if old_coarse else COARSE_LEN,
                  OLD_COARSE_HEAD if old_coarse else COARSE_HEAD, COARSE_SLOTS)


def staged(skills, coarse, tokenizer, text, old_coarse=False):
    """What the mod decides: a category, then a skill among that category's and "nothing"."""
    category = category_of(coarse, tokenizer, text, old_coarse)
    if category in ("TALKING", "ELSEWHERE"):
        return "NONE"
    options = SKILLS_OF[category] + ["NONE"]
    return choose(skills, tokenizer, text, options,
                  {name: SKILLS[name][0] for name in options}, MAX_LEN, HEAD_MAX_LEN, 16)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skills", required=True)
    parser.add_argument("--coarse", required=True)
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small")
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    parser.add_argument("--old-coarse", action="store_true",
                        help="a coarse model from before v3: old descriptions, 160 tokens, 80 of head")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.encoder)
    skills = onnxruntime.InferenceSession(args.skills, providers=["CPUExecutionProvider"])
    coarse = onnxruntime.InferenceSession(args.coarse, providers=["CPUExecutionProvider"])
    rows = [json.loads(line) for line in open(args.set, encoding="utf-8") if line.strip()]
    rows = [row for row in rows if not row["arguable"]]

    flat = right = 0
    wrong = []
    coarse_right = 0
    for row in rows:
        expected = row["expected"]
        everything = choose(skills, tokenizer, row["text"], OFFERED,
                            {name: SKILLS[name][0] for name in OFFERED},
                            MAX_LEN, HEAD_MAX_LEN, 16)
        category = category_of(coarse, tokenizer, row["text"], args.old_coarse)
        wanted_category = OF_SKILL.get(expected, "TALKING")
        coarse_right += category == wanted_category
        guess = staged(skills, coarse, tokenizer, row["text"], args.old_coarse)
        flat += everything == expected
        right += guess == expected
        if guess != expected:
            wrong.append((row["expected"], category, guess, row["text"]))

    print(f"every skill at once   {flat}/{len(rows)} = {flat / len(rows):.3f}")
    print(f"category first        {right}/{len(rows)} = {right / len(rows):.3f}")
    print(f"category correct      {coarse_right}/{len(rows)} = {coarse_right / len(rows):.3f}")
    print("\nstill wrong:")
    for expected, category, guess, text in wrong:
        print(f"  {expected:11} via {category:9} -> {guess:11} | {text[:58]}")


if __name__ == "__main__":
    main()
