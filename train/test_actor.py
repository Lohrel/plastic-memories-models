"""Checks for dialogues_actor.py: python test_actor.py (no test runner needed)."""
from catalogue import SKILLS
from dialogues_actor import asked_lines


def test_going_home_together_is_following_the_player():
    # GO_HOME is her going home on her own (LABELS.md): asked along, she follows the player home.
    assert not [line for line in asked_lines("GO_HOME") if "together" in line or "we should" in line]
    assert "let's head home together" in asked_lines("FOLLOW")
    assert "let's head home together" in SKILLS["FOLLOW"][1]
    assert "let's head home together" not in SKILLS["GO_HOME"][1]


def test_going_home_alone_is_still_asked():
    assert "would you head home?" in SKILLS["GO_HOME"][1]


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
