"""The options must fit each stage's head: python test_budget.py [--encoder NAME] (no test runner needed).

Laya's build_sequence gives the options (each "NAME: description" plus one marker token) the head
less 16 tokens; past that it cuts every option to an equal share, silently. The approved v15 router
wording came to 274 of 256 that way, which a count of the descriptions alone had missed (PROMPTS.md).
"""
import argparse
from itertools import combinations

from transformers import AutoTokenizer
from laya.common import build_head, render_options

import taxonomy
from build_route_data import ROUTES
from catalogue import SKILLS
from evaluate_cascade import INSTRUCTIONS, ROUTE, STAGE1, STAGE3

TOKENIZER = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
QUESTION_ROOM = 16


def option_tokens(options, tokenizer=None):
    tok = tokenizer or TOKENIZER
    rendered = render_options({"t": "choice", "ins": "", "crit": options})
    return sum(1 + len(tok(" " + text, add_special_tokens=False)["input_ids"][:48]) for text in rendered)


def assert_fits(options, head, label, tokenizer=None):
    tok = tokenizer or TOKENIZER
    used = option_tokens(options, tok)
    assert used <= head - QUESTION_ROOM, f"{label}: {used} > {head - QUESTION_ROOM}"
    _, markers, stats = build_head(tok, {"t": "choice", "ins": INSTRUCTIONS, "crit": options}, head)
    assert len(markers) == len(options), f"{label}: dropped markers ({len(markers)} != {len(options)})"
    assert stats["tokens_per_option"] is None, f"{label}: clamped to {stats['tokens_per_option']} tokens/option"


def test_the_gate_options_fit(tokenizer=None, head=STAGE1[1]):
    assert_fits(taxonomy.CATEGORIES, head, "gate", tokenizer)


def test_the_router_options_fit(tokenizer=None, head=ROUTE[1]):
    assert_fits(ROUTES, head, "router", tokenizer)


def test_the_skill_options_fit_for_any_two_groups(tokenizer=None, head=STAGE3[1]):
    nothing = {"NONE": SKILLS["NONE"][0]}
    for pair in combinations(sorted(taxonomy.GROUPS), 2):
        options = {skill: SKILLS[skill][0] for group in pair for skill in taxonomy.skills_in(group)}
        assert_fits(dict(options, **nothing), head, "+".join(pair), tokenizer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoder", help="check token budgets for another HuggingFace encoder")
    parser.add_argument("--gate-head", type=int, default=STAGE1[1])
    parser.add_argument("--route-head", type=int, default=ROUTE[1])
    parser.add_argument("--skills-head", type=int, default=STAGE3[1])
    args = parser.parse_args()
    tok = AutoTokenizer.from_pretrained(args.encoder) if args.encoder else TOKENIZER
    test_the_gate_options_fit(tok, args.gate_head)
    print("ok test_the_gate_options_fit")
    test_the_router_options_fit(tok, args.route_head)
    print("ok test_the_router_options_fit")
    test_the_skill_options_fit_for_any_two_groups(tok, args.skills_head)
    print("ok test_the_skill_options_fit_for_any_two_groups")
