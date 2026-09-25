"""Checks for the mined hard negatives: python test_negatives.py (no test runner needed)."""
import random

import taxonomy
from build_data import TEMPTED_SHARE, category_options, load_tempts


def test_a_weak_temptation_is_no_hard_negative():
    mined = {"i'll wash up in the river": {"group": "RESTING", "p": 0.4},
             "what a nice day": {"group": "FOOD", "p": 0.01}}
    assert load_tempts(mined, list(mined)) == {"i'll wash up in the river": "RESTING"}


def test_mined_lines_must_cover_the_current_lines():
    mined = {f"line {n}": {"group": "FOOD", "p": 0.5} for n in range(94)}
    lines = [f"line {n}" for n in range(100)]
    try:
        load_tempts(mined, lines)
    except ValueError:
        pass
    else:
        raise AssertionError("a stale mining was accepted")
    mined.update({f"line {n}": {"group": "FOOD", "p": 0.5} for n in range(94, 95)})
    assert len(load_tempts(mined, lines)) == 95


def test_a_tempted_line_meets_its_group_most_times_not_always():
    rng = random.Random(0)
    bath = set(taxonomy.skills_in("RESTING"))
    shown = [bath <= set(category_options("NONE", rng, "RESTING")) for _ in range(2000)]
    share = sum(shown) / len(shown)
    # Random draws land on RESTING now and then too.
    random_share = 1 / len(taxonomy.GROUPS)
    expected = TEMPTED_SHARE + (1 - TEMPTED_SHARE) * random_share
    assert abs(share - expected) < 0.04, share


def test_a_request_keeps_its_own_group():
    rng = random.Random(0)
    for _ in range(50):
        assert "SIT" in category_options("SLEEP", rng, "FOOD")
        assert "COOK" not in category_options("SLEEP", rng, "FOOD")


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
