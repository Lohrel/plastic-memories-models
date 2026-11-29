"""Record the fixture the mod's Java tests check themselves against.

The Java side re-implements laya's `build_sequence` and its own softmax, so the two can drift apart
without anything failing loudly: the model would simply answer slightly worse in game. This writes
down, for a handful of messages, the exact token ids, option markers and probabilities produced
here, and the mod asserts it produces the same.

Two things must match the mod or the recording is worthless: the option descriptions (they are
model input, and live in SkillId.java) and the ONNX Runtime version (1.22 in the mod's jar; newer
ORT gives slightly different numbers for the same model).

    python record_golden.py --model ../checkpoints/clean-56m-v4/model-int8.onnx \
        --out ".../Plastic Memories Project/src/test/resources/decision/golden.json"
"""
import argparse
import json
from pathlib import Path

import numpy as np
import onnxruntime
from laya.common import build_sequence
from transformers import AutoTokenizer

from catalogue import SKILLS

MAX_LEN = 320
HEAD_MAX_LEN = 220
SLOTS = 16
INSTRUCTIONS = "What is the player asking for?"

# Messages worth pinning: one per implemented skill, one that asks for nothing, and one in another
# language, because the language part is the whole reason the model exists.
IMPLEMENTED = ["COOK", "GIVE_FOOD", "FOLLOW", "WAIT", "FACE_PLAYER", "NONE"]
CASES = [
    ("Could you go chop some firewood?", ["CHOP", "COOK", "NONE"]),
    ("Could you cook something for me?", IMPLEMENTED),
    # Cooking and fetching read alike and mean different work, so both are pinned.
    ("bring me something to eat", IMPLEMENTED),
    ("follow me please", IMPLEMENTED),
    ("wait here", IMPLEMENTED),
    ("nice weather today", IMPLEMENTED),
    ("Pode cozinhar algo para mim?", IMPLEMENTED),
]


class RecordingTokenizer:
    """Passes everything through, and remembers what was tokenised so Java can replay it."""

    def __init__(self, tokenizer):
        self.tokenizer = tokenizer
        self.pieces = {}

    def __call__(self, text, **kwargs):
        encoded = self.tokenizer(text, **kwargs)
        self.pieces[text] = list(encoded["input_ids"])
        return encoded

    def __getattr__(self, name):
        return getattr(self.tokenizer, name)


def run(session, ids, markers, option_count, pad_id):
    input_ids = np.full((1, MAX_LEN), pad_id, dtype=np.int64)
    attention = np.zeros((1, MAX_LEN), dtype=np.int64)
    input_ids[0, : len(ids)] = ids
    attention[0, : len(ids)] = 1
    marker_pos = np.zeros((1, SLOTS), dtype=np.int64)
    marker_mask = np.zeros((1, SLOTS), dtype=bool)
    marker_pos[0, : len(markers)] = markers
    marker_mask[0, : len(markers)] = True
    logits = session.run(None, {"input_ids": input_ids, "attention_mask": attention,
                                "marker_pos": marker_pos, "marker_mask": marker_mask})[0][0]
    return logits[:option_count]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--encoder", default="jhu-clsp/mmBERT-small",
                        help="the tokenizer the model was trained with; its tokenizer.json is what "
                             "the mod ships, so the two stay in step")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    tokenizer = RecordingTokenizer(AutoTokenizer.from_pretrained(args.encoder))
    session = onnxruntime.InferenceSession(args.model, providers=["CPUExecutionProvider"])

    cases = []
    for text, names in CASES:
        options = {name: SKILLS[name][0] for name in names}
        question = {"t": "choice", "ins": INSTRUCTIONS, "crit": options}
        ids, markers = build_sequence(tokenizer, text, question,
                                      max_len=MAX_LEN, head_max_len=HEAD_MAX_LEN)
        assert len(markers) == len(names), "an option marker was truncated away"
        logits = run(session, ids, markers, len(names), tokenizer.pad_token_id)
        exponentials = np.exp(logits - logits.max())
        probabilities = exponentials / exponentials.sum()
        cases.append({
            "text": text,
            "options": options,
            "ids": [int(i) for i in ids],
            "markers": [int(m) for m in markers],
            "logits": [round(float(v), 6) for v in logits],
            "best": names[int(np.argmax(probabilities))],
            "probabilities": {name: round(float(p), 6) for name, p in zip(names, probabilities)},
        })

    golden = {
        "instructions": INSTRUCTIONS,
        "maxLength": MAX_LEN,
        "slots": SLOTS,
        "headMaxLength": HEAD_MAX_LEN,
        "onnxRuntime": onnxruntime.__version__,
        "specialTokens": {"cls": tokenizer.cls_token_id, "sep": tokenizer.sep_token_id,
                          "mask": tokenizer.mask_token_id, "pad": tokenizer.pad_token_id},
        "pieces": tokenizer.pieces,
        "cases": cases,
    }
    Path(args.out).write_text(json.dumps(golden, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote %s: %d cases, %d recorded tokenisations, onnxruntime %s"
          % (args.out, len(cases), len(tokenizer.pieces), onnxruntime.__version__))


if __name__ == "__main__":
    main()
