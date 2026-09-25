"""Checks that generated lines read like something a person would type: python test_roleplay.py.

Measured on the built catalogue (review of 2026-09-25, REVIEW.md "Generator fixes"): "would you let's
eat together" (56 lines), "bring me some food for me" (95), doubled "please" and tags (64), "i'll wait
here" after "come with me", "sit down, we should get moving".
"""
import re

import roleplay
from catalogue import BEYOND, SKILLS

# What the generator made: people's own lines read as they were written ("can you fix my sword for me?").
WRITTEN = roleplay.written_lines()
LINES = [(skill, line) for skill, (_, lines) in SKILLS.items() for line in lines if line not in WRITTEN]
LINES += [("BEYOND", line) for line in BEYOND if line not in WRITTEN]
HEDGE = r"(can you|could you|would you|will you|i need you to|do you think you could|be a dear and)"


def offending(pattern, lines=LINES):
    return [(skill, line) for skill, line in lines if re.search(pattern, line.lower())]


def test_a_request_word_goes_before_a_verb():
    assert not offending(HEDGE + r" (let'?s|we|you|i|eyes|never|don't)\b")
    assert not offending(r"\bplease (we|you|i|eyes|never)\b")


# Set phrases of the wrappings, not the request: "excuse me, mine coal for me" says "me" once.
SET_PHRASES = re.compile(r"excuse me|the state of me|my feet are killing me|my friend")


def test_nothing_is_said_twice():
    doubled = [(s, l) for s, l in LINES if re.search(r"\b(me|us)\b.*\bfor me[.!?]*$", SET_PHRASES.sub("", l.lower()))]
    assert not doubled, doubled[:5]
    assert not offending(r"\bplease\b.*\bplease\b")
    assert not offending(r"\b(would|will|can|could) you\b.*, would you\?$")
    assert not offending(r"(you think you could|i need you to)\b.*, would you\?$")
    # a core that takes no request word takes no "would you?" or "for me" either
    reasons = re.compile("|".join(re.escape(reason) for reason in roleplay.CONTEXT))
    bare = [(s, l) for s, l in LINES
            if re.search(r"(^|[,.] |\* )(please )?(let'?s|we should|you can|you should|i want)\b.*(, would you\?| for me)$",
                         reasons.sub("", l.lower()))]
    assert not bare, bare[:5]


def test_an_order_is_not_turned_into_a_question():
    assert not offending(r"^(?!.*\b(can|could|would|will) you\b)(?!.*you think you could).*\? i'm exhausted")


def test_she_is_not_left_waiting_where_she_goes_with_the_player():
    away = {"COOK", "CHOP", "FISH", "PROSPECT", "HUNT", "FETCH_ITEM", "STORE_ITEM", "TRADE", "SORT_CHEST",
            "CRAFT", "SMELT", "REPAIR", "HARVEST", "PLANT", "FEED_ANIMALS", "BREED_ANIMALS", "TEND_ANIMALS",
            "GUARD", "BEYOND"}
    assert not [(s, l) for s, l in offending(r", i'll wait here") if s not in away]
    assert not offending(r"(we should get moving|the others are waiting|i have a long way to go).*i'll wait here")


def test_the_reason_does_not_contradict_the_request():
    rest = {"SIT", "SLEEP", "WATCH_SKY", "BATH", "DANCE", "SING", "PET_ANIMAL", "EAT"}
    staying = {"WAIT", "GUARD", "KEEP_WATCH", "TAKE_SHELTER"}
    assert not [(s, l) for s, l in offending(r"we should get moving|the others are waiting|i have a long way to go")
                if s in rest | staying]
    assert not [(s, l) for s, l in offending(r"i brought you something") if s.startswith("GIVE_")]
    assert not [(s, l) for s, l in offending(r"i want to show you something") if s in {"WAIT", "GO_HOME", "SLEEP"}]


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
