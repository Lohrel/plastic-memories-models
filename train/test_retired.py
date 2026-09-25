"""Checks for retired skills: python test_retired.py (no test runner needed)."""
import taxonomy
from catalogue import SKILLS
from evaluate_cascade import FOLDED
from export_catalogue import RETIRED


def test_waving_and_bowing_are_not_asked_for():
    # ADR 024 in the mod: gestures come from her reply; "wave at me" is talk, and she answers with a wave.
    for skill in ("WAVE", "BOW"):
        assert skill not in SKILLS and skill not in taxonomy.GROUP_OF, skill
        assert FOLDED[skill] == "NONE" and skill in RETIRED, skill
    assert "wave at me" in SKILLS["NONE"][1]
    assert "bow" in SKILLS["NONE"][1]


def test_a_retired_skill_brings_its_written_lines_not_a_flood_of_wrappings():
    waving = [line for line in SKILLS["NONE"][1] if "wave" in line.lower() or "bow" in line.lower().split()]
    assert len(waving) < 200, len(waving)


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
