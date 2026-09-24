"""Fresh phrasings for the skills added after the play set was collected. Written by hand, not from
play, and not in the seeds: a probe of whether the new skills are recognised at all, never the
ruler. The ruler stays data/play-eval.jsonl."""
import argparse
import numpy as np
import onnxruntime
from transformers import AutoTokenizer
import evaluate_two_stage as two

PROBES = [
    ("Hey, stop that right now!", "STOP"), ("ok you can stop, never mind the wood", "STOP"),
    ("forget the fish, stop", "STOP"),
    ("go wait by the fountain for me", "WAIT"), ("stay over there by the tree", "WAIT"),
    ("I'm filthy after the mine, let's go wash in the pond", "BATH"), ("go have a bath, you smell like smoke", "BATH"),
    ("whoa, look over there! a shooting star", "LOOK_THERE"), ("look at that tower on the hill", "LOOK_THERE"),
    ("do you see that ship?", "LOOK_THERE"),
    ("let's sit on the hill and watch the sunset", "WATCH_SKY"), ("the stars are out, come watch them with me", "WATCH_SKY"),
    ("go pet the cat, she likes you", "PET_ANIMAL"), ("say hi to my wolf, give him a scratch", "PET_ANIMAL"),
    ("can you take me to the blacksmith?", "SHOW_ME"), ("I'm new here, show me around the village", "SHOW_ME"),
    ("where do you live? show me", "SHOW_ME"),
    ("let's have dinner together tonight", "SHARE_MEAL"), ("sit down and eat with me, I made stew", "SHARE_MEAL"),
    # Traps: the same words, asking for nothing.
    ("I took a long bath yesterday", "NONE"), ("the sunset yesterday was beautiful", "NONE"),
    ("look, I'm sorry about earlier", "NONE"), ("my cat hates baths", "NONE"),
    ("the blacksmith told me about you", "NONE"), ("I'll stop by the market later", "NONE"),
    ("let me show you what I found", "NONE"), ("we ate at the tavern last night", "NONE"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skills", required=True)
    parser.add_argument("--coarse", required=True)
    parser.add_argument("--old-coarse", action="store_true")
    args = parser.parse_args()
    tok = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
    skills = onnxruntime.InferenceSession(args.skills, providers=["CPUExecutionProvider"])
    coarse = onnxruntime.InferenceSession(args.coarse, providers=["CPUExecutionProvider"])
    right = 0
    for text, want in PROBES:
        got = two.staged(skills, coarse, tok, text, args.old_coarse)
        right += got == want
        print(f"{'ok' if got == want else 'XX'}  {want:<11} {got:<11} {text}")
    print(f"{right}/{len(PROBES)}")


if __name__ == "__main__":
    main()
