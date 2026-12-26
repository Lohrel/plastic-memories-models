"""Score the three-stage cascade (ADR 014) on real play lines, the way the mod runs it.

Category, then group, then skill, each a choice among a few described options. A line labelled
BEYOND counts as right when the NPC does nothing, since she must not act on it; answering "beyond
her" exactly is reported on its own line.

    python evaluate_cascade.py --coarse ../checkpoints/coarse-v6/model-int8.onnx --groups ../checkpoints/group-v1/model-int8.onnx \\
        --skills ../checkpoints/clean-56m-v11/model-int8.onnx
"""
import argparse
import collections
import json
from pathlib import Path

import numpy as np
import onnxruntime
from laya.common import build_sequence
from transformers import AutoTokenizer

import taxonomy
from catalogue import SKILLS
from evaluate_play import HEAD_MAX_LEN, MAX_LEN

INSTRUCTIONS = "What is the player asking for?"
STAGE1 = (256, 176, 5)
STAGE2 = (224, 128, 6)
STAGE3 = (MAX_LEN, HEAD_MAX_LEN, 16)
ROUTE = (352, 272, 16)
NOTHING = {"NONE": SKILLS["NONE"][0]}
FOLDED = {skill: into for skill, into in {"SHARE_MEAL": "EAT", "SHOW_MOOD": "NONE", "WAVE": "NONE", "BOW": "NONE"}.items() if skill not in SKILLS}
DEFAULT_ENCODER = "jhu-clsp/mmBERT-small"


def load_tokenizer(explicit=None, *candidate_dirs):
    """Load tokenizer from an explicit path/model id, a checkpoint dir with tokenizer.json, or mmBERT-small."""
    if explicit:
        return AutoTokenizer.from_pretrained(explicit)
    for folder in candidate_dirs:
        if folder and (Path(folder) / "tokenizer.json").exists():
            return AutoTokenizer.from_pretrained(str(folder))
    return AutoTokenizer.from_pretrained(DEFAULT_ENCODER)


def load_stage_shape(session, checkpoint_dir, default_shape, head_override=None):
    """Resolve (length, head_length, slots) from ONNX tensor shapes + meta.json, falling back to default_shape."""
    length, head, slots = default_shape
    meta_path = Path(checkpoint_dir) / "meta.json" if checkpoint_dir else None
    if meta_path and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        length = meta.get("length", length)
        head = meta.get("head_length", head)
        slots = meta.get("slots", slots)
    for inp in session.get_inputs():
        if inp.name == "input_ids" and isinstance(inp.shape[-1], int):
            length = inp.shape[-1]
        elif inp.name == "marker_pos" and isinstance(inp.shape[-1], int):
            slots = inp.shape[-1]
    if head_override:
        head = head_override
    return (length, head, slots)


def probabilities(session, tokenizer, text, options, shape):
    """Each option's probability, from a model exported at this stage's length and slot count."""
    length, head, slots = shape
    ids, markers = build_sequence(tokenizer, text, {"t": "choice", "ins": INSTRUCTIONS, "crit": options},
                                  max_len=length, head_max_len=head)
    input_ids = np.full((1, length), tokenizer.pad_token_id, dtype=np.int64)
    attention = np.zeros((1, length), dtype=np.int64)
    input_ids[0, : len(ids)] = ids
    attention[0, : len(ids)] = 1
    marker_pos = np.zeros((1, slots), dtype=np.int64)
    marker_mask = np.zeros((1, slots), dtype=bool)
    marker_pos[0, : len(markers)] = markers
    marker_mask[0, : len(markers)] = True
    logits = session.run(None, {"input_ids": input_ids, "attention_mask": attention,
                                "marker_pos": marker_pos, "marker_mask": marker_mask})[0][0][:len(options)]
    exponentials = np.exp(logits - logits.max())
    return dict(zip(options, exponentials / exponentials.sum()))


class Cascade:
    def __init__(self, coarse, groups, skills, tokenizer, widen_below):
        self.coarse, self.groups, self.skills, self.tok = coarse, groups, skills, tokenizer
        self.widen_below = widen_below

    def decide(self, text):
        """Returns (category, group or None, answer), the answer being a skill, NONE or BEYOND."""
        category = max(probabilities(self.coarse, self.tok, text, taxonomy.CATEGORIES, STAGE1).items(),
                       key=lambda item: item[1])[0]
        if category == "TALKING":
            return category, None, "NONE"
        if category == taxonomy.BEYOND:
            return category, None, taxonomy.BEYOND
        groups = probabilities(self.groups, self.tok, text,
                               dict(taxonomy.group_criteria(category), **NOTHING), STAGE2)
        ranked = sorted(groups.items(), key=lambda item: -item[1])
        if ranked[0][0] == "NONE":
            return category, None, "NONE"
        chosen = [ranked[0][0]]
        # Not sure between two groups: offer both groups' skills rather than bet on one.
        if ranked[0][1] < self.widen_below and ranked[1][0] != "NONE":
            chosen.append(ranked[1][0])
        options = {skill: SKILLS[skill][0] for group in chosen for skill in taxonomy.skills_in(group)}
        skills = probabilities(self.skills, self.tok, text, dict(options, **NOTHING), STAGE3)
        return category, "+".join(chosen), max(skills.items(), key=lambda item: item[1])[0]


class Routed:
    """The two-stage alternative: straight to the group (build_route_data.py), then the skill."""

    def __init__(self, route, skills, tokenizer, widen_below):
        from build_route_data import ROUTES
        self.routes, self.route, self.skills, self.tok = ROUTES, route, skills, tokenizer
        self.widen_below = widen_below

    def decide(self, text):
        ranked = sorted(probabilities(self.route, self.tok, text, self.routes, ROUTE).items(),
                        key=lambda item: -item[1])
        top = ranked[0][0]
        if top == "TALKING":
            return top, None, "NONE"
        if top == taxonomy.BEYOND:
            return top, None, taxonomy.BEYOND
        chosen = [top]
        if ranked[0][1] < self.widen_below and ranked[1][0] in taxonomy.GROUPS:
            chosen.append(ranked[1][0])
        options = {skill: SKILLS[skill][0] for group in chosen for skill in taxonomy.skills_in(group)}
        skills = probabilities(self.skills, self.tok, text, dict(options, **NOTHING), STAGE3)
        return taxonomy.GROUPS[top][0], "+".join(chosen), max(skills.items(), key=lambda item: item[1])[0]


class Hybrid:
    """The gate's talk/act call (its strength), then the router's group pick (its strength), then the skill.

    With in_category, the router only chooses among the groups of the category the gate chose.
    """

    def __init__(self, coarse, route, skills, tokenizer, widen_below, in_category, second_opinion=False,
                 stage1=STAGE1, route_shape=ROUTE, stage3=STAGE3):
        self.second_opinion = second_opinion
        from build_route_data import ROUTES
        self.coarse, self.route, self.skills, self.tok = coarse, route, skills, tokenizer
        self.routes, self.widen_below, self.in_category = ROUTES, widen_below, in_category
        self.stage1, self.route_shape, self.stage3 = stage1, route_shape, stage3

    def decide(self, text):
        category = max(probabilities(self.coarse, self.tok, text, taxonomy.CATEGORIES, self.stage1).items(),
                       key=lambda item: item[1])[0]
        if category == "TALKING":
            return category, None, "NONE"
        if category == taxonomy.BEYOND:
            return category, None, taxonomy.BEYOND
        ranked = sorted(probabilities(self.route, self.tok, text, self.routes, self.route_shape).items(),
                        key=lambda item: -item[1])
        if self.second_opinion and ranked[0][0] in ("TALKING", taxonomy.BEYOND):
            # Both models must agree it is a request before the NPC acts on it.
            return category, None, "NONE"
        allowed = set(taxonomy.groups_in(category)) if self.in_category else set(taxonomy.GROUPS)
        groups = [(group, p) for group, p in ranked if group in allowed]
        chosen = [groups[0][0]]
        if groups[0][1] < self.widen_below and len(groups) > 1:
            chosen.append(groups[1][0])
        options = {skill: SKILLS[skill][0] for group in chosen for skill in taxonomy.skills_in(group)}
        skills = probabilities(self.skills, self.tok, text, dict(options, **NOTHING), self.stage3)
        return category, "+".join(chosen), max(skills.items(), key=lambda item: item[1])[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--coarse")
    parser.add_argument("--groups")
    parser.add_argument("--route", help="score the two-stage alternative instead: route model, then skills")
    parser.add_argument("--hybrid", action="store_true",
                        help="with --coarse and --route: the gate decides talk or act, the router the group")
    parser.add_argument("--in-category", action="store_true", help="hybrid: route only within the gate's category")
    parser.add_argument("--second-opinion", action="store_true",
                        help="hybrid: do nothing when the router also thinks it is talk or beyond her")
    parser.add_argument("--skills", required=True)
    parser.add_argument("--tokenizer", help="tokenizer name or folder (defaults to skills' folder or mmBERT-small)")
    parser.add_argument("--set", default="../data/play-eval.jsonl")
    parser.add_argument("--widen-below", type=float, default=0.6)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    skills_dir = Path(args.skills).resolve().parent
    tok = load_tokenizer(args.tokenizer, skills_dir)
    load = lambda path: onnxruntime.InferenceSession(path, providers=["CPUExecutionProvider"])
    if args.hybrid:
        coarse_sess, route_sess, skills_sess = load(args.coarse), load(args.route), load(args.skills)
        stage1 = load_stage_shape(coarse_sess, Path(args.coarse).resolve().parent, STAGE1)
        route_shape = load_stage_shape(route_sess, Path(args.route).resolve().parent, ROUTE)
        stage3 = load_stage_shape(skills_sess, skills_dir, STAGE3)
        cascade = Hybrid(coarse_sess, route_sess, skills_sess, tok, args.widen_below,
                         args.in_category, args.second_opinion, stage1=stage1, route_shape=route_shape, stage3=stage3)
    elif args.route:
        cascade = Routed(load(args.route), load(args.skills), tok, args.widen_below)
    else:
        cascade = Cascade(load(args.coarse), load(args.groups), load(args.skills), tok, args.widen_below)

    rows = [json.loads(line) for line in open(args.set, encoding="utf-8") if line.strip()]
    rows = [row for row in rows if not row["arguable"]]
    tally = collections.defaultdict(lambda: [0, 0])
    wrong = []
    for row in rows:
        # Skills folded into others since the play set was labelled (2026-09-25 wording study).
        expected = FOLDED.get(row["expected"], row["expected"])
        category, group, answer = cascade.decide(row["text"])
        right = answer == expected or (expected == taxonomy.BEYOND and answer == "NONE")
        buckets = ["all", "player " + row.get("player", "lohrel"),
                   "beyond" if expected == taxonomy.BEYOND else "talk" if expected == "NONE" else "request"]
        if not row["seen"]:
            buckets.append("unseen")
        for bucket in buckets:
            tally[bucket][0] += right
            tally[bucket][1] += 1
        if expected == taxonomy.BEYOND:
            tally["beyond, exactly"][0] += answer == taxonomy.BEYOND
            tally["beyond, exactly"][1] += 1
        if not right:
            wrong.append((expected, category, group, answer, row["text"]))
    for bucket, (right, total) in tally.items():
        print(f"{bucket:<16} {right:>3}/{total:<3} = {right / total:.3f}")
    print("\nwrong:")
    for expected, category, group, answer, text in wrong:
        print(f"  {expected:<11} via {category:<9} {str(group):<20} -> {answer:<11} | {text[:70]}")


if __name__ == "__main__":
    main()
