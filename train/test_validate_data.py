"""Tests for validate_data.py and English-only build_data.py: python test_validate_data.py."""
import tempfile
from pathlib import Path

import build_data
import validate_data


def test_duplicate_dict_keys_are_caught():
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write('DATA = {"CHOP": ["a"], "FISH": ["b"], "CHOP": ["c"]}\n')
        path = Path(tmp.name)
    try:
        errors = validate_data.check_duplicate_dict_keys([path])
        assert len(errors) == 1 and "CHOP" in errors[0], errors
    finally:
        path.unlink()


def test_cross_label_collisions_are_caught():
    errors = validate_data.check_cross_label_collisions([("CHOP", "Cut wood!"), ("FETCH_ITEM", "cut wood")])
    assert len(errors) == 1 and "cut wood" in errors[0], errors


def test_string_hygiene_catches_doubled_words_and_unclosed_asterisks():
    errors = validate_data.check_string_hygiene([
        ("HUG", "hey hey there, can i have a hug"),
        ("SIT", "*pats bench sit down"),
        ("CHOP", "chop chop lol"),
    ])
    assert len(errors) == 2, errors


def test_play_set_leak_and_scene_are_caught():
    play = [
        {"text": "*Back at home* cook us dinner please", "expected": "COOK", "seen": False},
        {"text": "follow me", "expected": "FOLLOW", "seen": True},
    ]
    errors, warnings = validate_data.check_play_set_leaks(
        [("COOK", "cook us dinner please"), ("COOK", "*Back at home* roast the beef"), ("FOLLOW", "follow me")],
        play,
        scenes=["*Back at home*"],
        folded={},
    )
    assert any("roleplay.SCENES" in e for e in errors), errors
    assert any("play-set scene in training" in w for w in warnings), warnings


def test_english_only_skill_examples_excludes_portuguese():
    rows = build_data.skill_examples(with_translations=False, locales=["en"])
    assert rows and all(row[1] == "en" for row in rows), {row[1] for row in rows}
    both = build_data.skill_examples(with_translations=False, locales=["en", "pt"])
    assert any(row[1] == "pt" for row in both)


def test_current_repository_passes_hard_validation():
    errors, _ = validate_data.validate_all()
    assert not errors, errors


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
