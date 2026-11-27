"""DRAFT for the user's review, not read by any builder: lines for the misread found in play on 2026-11-27.

Router route-v4 sends "fetch/bring me + a number + a raw material or fruit" to GATHERING at 1.00, so "can you
fetch me 3 apples?" is CHOP, "bring me 3 apples" HARVEST, "fetch me 10 cobblestone" PROSPECT. LABELS.md rule
7 says the opposite: what is asked for is fetched (food GIVE_FOOD, materials FETCH_ITEM); chopping, mining and
hunting start only when said outright. The v15 data follows rule 7 but has almost no lines of this shape.

Each block: the asked-for lines, then contrast lines where the work IS said outright, so the model learns
where fetching ends and gathering begins. Written in the user's style; none within 0.75 of a play-set line
(checked by `python draft_fetch_v15.py`). Once reviewed, accepted lines move into dialogues_contrast.py.
"""

FETCH = {
    # Materials asked for: brought from storage, whatever word asks for them.
    "FETCH_ITEM": [
        "fetch me 10 cobblestone from storage",
        "can you fetch me 16 oak logs?",
        "bring me 2 logs, I need to fix the fence",
        "grab me 5 iron ingots, would you?",
        "love, could you bring me 20 stone? the wall needs finishing",
        "*Covered in sawdust* fetch me 8 planks, please",
        "can you get me a stack of cobblestone?",
        "dude, bring me 3 coal for the furnace",
        "fetch me some wood from the chest",
        "Felix, grab me 4 copper ingots from storage?",
        "bring me a dozen torches, it's getting dark",
        "can you fetch me 12 glass panes? I'm doing the windows",
        "get me 6 bricks, the chimney is almost done",
        "*Late evening* could you bring me 10 sticks?",
        "fetch me all the sand we have",
    ],
    # Food asked for: brought from the kitchen, even food that grows on trees or in fields.
    "GIVE_FOOD": [
        "would you fetch me 4 apples from the kitchen?",
        "fetch me 5 carrots from the kitchen",
        "bring me 2 apples, I'm starving",
        "grab me some bread, would you?",
        "love, fetch me 4 baked potatoes?",
        "*After work* could you bring me 3 cooked salmon?",
        "dude, get me 6 sweet berries",
        "bring me a melon slice or two",
        "Felix, fetch me 2 pumpkin pies from the kitchen?",
        "can you grab me 8 apples for the trip?",
    ],
}

# The same kind of sentence with the work said outright: these stay gathering.
GATHER = {
    "CHOP": [
        "chop me 16 oak logs",
        "can you cut down 3 trees for wood?",
        "take the axe and fell that birch, I need 10 logs",
    ],
    "PROSPECT": [
        "mine me 10 cobblestone",
        "go down the mine and dig up 5 iron ore",
    ],
    "HARVEST": [
        "harvest the wheat field, we need 20 wheat",
        "can you pick the carrots in the garden? replant them after",
    ],
}


if __name__ == "__main__":
    import json
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from recordings_review import closest
    play = [json.loads(line)["text"] for line in open(os.path.join(os.path.dirname(__file__), "..", "data",
                                                                  "play-eval.jsonl")) if line.strip()]
    lines = [(label, line) for block in (FETCH, GATHER) for label, texts in block.items() for line in texts]
    close = [(label, line, *closest(line, play)) for label, line in lines]
    close = [c for c in close if c[3] >= 0.75]
    print(f"{len(lines)} draft lines; {len(close)} within 0.75 of a play-set line")
    for label, line, near, ratio in close:
        print(f"  {ratio:.2f} {label}: {line!r} ~ {near!r}")
