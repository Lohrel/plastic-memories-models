"""The options must fit each stage's head: python test_budget.py (no test runner needed).

Laya's build_sequence gives the options (each "NAME: description" plus one marker token) the head
less 16 tokens; past that it cuts every option to an equal share, silently. The approved v15 router
wording came to 274 of 256 that way, which a count of the descriptions alone had missed (PROMPTS.md).
"""
from itertools import combinations

from transformers import AutoTokenizer
from laya.common import render_options

import taxonomy
from build_route_data import ROUTES
from catalogue import SKILLS
from evaluate_cascade import ROUTE, STAGE3

TOKENIZER = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
QUESTION_ROOM = 16


def option_tokens(options):
    rendered = render_options({"t": "choice", "ins": "", "crit": options})
    return sum(1 + len(TOKENIZER(" " + text, add_special_tokens=False)["input_ids"][:48]) for text in rendered)


def test_the_router_options_fit():
    head = ROUTE[1]
    assert option_tokens(ROUTES) <= head - QUESTION_ROOM, option_tokens(ROUTES)


def test_the_skill_options_fit_for_any_two_groups():
    head = STAGE3[1]
    nothing = {"NONE": SKILLS["NONE"][0]}
    for pair in combinations(sorted(taxonomy.GROUPS), 2):
        options = {skill: SKILLS[skill][0] for group in pair for skill in taxonomy.skills_in(group)}
        assert option_tokens(dict(options, **nothing)) <= head - QUESTION_ROOM, pair


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
