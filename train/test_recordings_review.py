"""Checks for recordings_review.py: python test_recordings_review.py (no test runner needed)."""
import json
import os
import tempfile

import recordings_review as review

PLAY = ["can you fetch me 3 apples?", "let's dance my friend! the music is incredible!"]
KNOWN = {"NONE", "BEYOND", "SIT", "GIVE_FOOD", "FETCH_ITEM"}
TRAINED = {"follow me": "FOLLOW", "sit down": "SIT"}


def recorded(*lines):
    return [dict(npc="Felix", player=text, reply="...", decision=decision, source=f"s:{n}", **extra)
            for n, (text, decision, extra) in enumerate(lines)]


def test_sheet_flags_play_set_lines_and_keeps_the_dispute():
    rows = review.sheet(recorded(("can you fetch me 3 apples", "CHOP", {}),
                                 ("here is a good spot to sit", "SIT", {"disputed": True, "llm": "SIT"}),
                                 ("here is a good spot to sit", "SIT", {}),
                                 ("love you! *kiss*", "NONE", {}),
                                 ("love you! *kiss*", "KISS", {"disputed": True, "llm": "KISS"})),
                        PLAY, written=["here is a good spot to sit down"])
    assert len(rows) == 3, "a line said twice is reviewed once"
    assert rows[2]["disputed"] and rows[2]["llm"] == "KISS", "a dispute on a later saying is kept"
    assert rows[0]["near_play"] == PLAY[0] and rows[0]["label"] == "CHOP" and rows[0]["use"] == ""
    assert rows[1]["disputed"] and rows[1]["llm"] == "SIT" and rows[1]["near_written"]


def test_apply_writes_reviewed_lines_where_they_belong():
    with tempfile.TemporaryDirectory() as folder:
        module, play = os.path.join(folder, "dialogues_recorded.py"), os.path.join(folder, "play.jsonl")
        open(play, "w").close()
        rows = [
            {"text": "grab me some bread from the kitchen", "label": "GIVE_FOOD", "use": "train"},
            {"text": "I fished a giant squid once", "label": "NONE", "use": "train"},
            {"text": "Can you fetch me 3 apples??", "label": "GIVE_FOOD", "use": "train"},
            {"text": "build me a castle", "label": "BEYOND", "use": "play"},
            {"text": "not looked at yet", "label": "NONE", "use": ""},
            {"text": "a typo in the label", "label": "GIV_FOOD", "use": "train"},
            {"text": "never mind this one", "label": "NONE", "use": "skip"},
        ]
        trained, ruled, refused = review.apply(rows, PLAY, "lohrel", module=module, play_set=play, known=KNOWN,
                                               trained_on=dict(TRAINED))
        skills, talk, beyond = review.read_module(module)
        assert skills == {"GIVE_FOOD": ["grab me some bread from the kitchen"]}, skills
        assert talk == ["I fished a giant squid once"] and beyond == []
        assert ruled == ["build me a castle"]
        assert json.loads(open(play).read()) == {"text": "build me a castle", "expected": "BEYOND",
                                                 "arguable": False, "seen": False, "player": "lohrel"}
        why = dict(refused)
        assert "play-set line" in why["Can you fetch me 3 apples??"], "too close to the ruler to train on"
        assert "not reviewed" in why["not looked at yet"] and "unknown label" in why["a typo in the label"]
        # Applied again: nothing is written twice.
        again, _, _ = review.apply(rows[:1], PLAY, "lohrel", module=module, play_set=play, known=KNOWN,
                                   trained_on=dict(TRAINED))
        assert again == [] and review.read_module(module)[0] == skills


def test_play_lines_are_marked_seen_and_kept_from_training_in_the_same_run():
    with tempfile.TemporaryDirectory() as folder:
        module, play = os.path.join(folder, "dialogues_recorded.py"), os.path.join(folder, "play.jsonl")
        with open(play, "w") as f:
            f.write(json.dumps({"text": "old line", "expected": "NONE"}))  # no newline at its end
        rows = [
            {"text": "come with me to the lake please", "label": "FETCH_ITEM", "use": "train"},
            {"text": "come with me to the lake", "label": "FETCH_ITEM", "use": "play"},
            {"text": "follow me!", "label": "FETCH_ITEM", "use": "play"},
            {"text": "sit down", "label": "NONE", "use": "train"},
        ]
        trained, ruled, refused = review.apply(rows, PLAY, "zeh", module=module, play_set=play, known=KNOWN,
                                               trained_on=dict(TRAINED))
        added = [json.loads(line) for line in open(play).read().splitlines()]
        assert len(added) == 3, "the old last line keeps its own line"
        assert added[1]["text"] == "come with me to the lake" and not added[1]["seen"]
        assert added[2]["text"] == "follow me!" and added[2]["seen"], "close to a training line: seen"
        why = dict(refused)
        assert "play-set line" in why["come with me to the lake please"], "the play line added in this run counts"
        assert "already trained as SIT" in why["sit down"]
        assert trained == []


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
