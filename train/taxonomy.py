"""The decision cascade (ADR 014): category, then group, then skill.

Every stage is a choice among described options, and the descriptions below are what the models read.
They must match the mod's SkillCategory and SkillGroup word for word, as the skill descriptions in
catalogue.py must match SkillId.

No group holds more than five skills, so with "nothing" beside them no stage ever chooses among more
than six options. A skill that is recognised but not built yet sits in its group like any other: the
mod answers it in character as beyond her for now.
"""

# Stage 1. TALKING and BEYOND end the cascade: nothing is asked for, or nothing she could ever do.
CATEGORIES = {
    "WORK": "the player asks her to do work: food and eating, gathering, fetching or putting away "
            "items, crafting, farming and animals",
    "COMPANY": "the player asks her to come along, go somewhere, stay, stop, rest, look at "
               "something, or keep them safe",
    "AFFECTION": "the player asks her for affection or play, or gives it for her to return: a hug, a "
                 "kiss, a dance, a song, a greeting, a playful shove, petting an animal, or a gift from her",
    "TALKING": "nothing is asked of her: the player is talking, asking questions, or telling what they "
               "themselves are doing or will do",
    "BEYOND": "the player asks her for something no villager could do: attack or kill someone, build, "
              "fly, travel to other worlds, or make things appear",
}

# Stage 2, per category.
GROUPS = {
    "FOOD": ("WORK", "food: cooking, handing the player food, or her eating, alone or with the player"),
    "GATHERING": ("WORK", "gathering: wood, fish, ore, crops, hunting"),
    "ITEMS": ("WORK", "items: fetching something from a chest, putting things away, giving, trading, "
                      "sorting"),
    "CRAFTING": ("WORK", "crafting: making, smelting or repairing an item"),
    "FARM": ("WORK", "farm and animals: planting, feeding, breeding, shearing or milking"),
    "GOING": ("COMPANY", "going places: follow, wait, stop, lead the way, go home"),
    "ATTENTION": ("COMPANY", "attention: look at the player, or at something they point out"),
    "RESTING": ("COMPANY", "resting: sit, sleep, bathe, watch the sky"),
    "PROTECTION": ("COMPANY", "protection: guard a place, defend the player, keep watch, take shelter"),
    "TOUCH": ("AFFECTION", "touch: a hug, a kiss, holding hands, petting an animal"),
    "PLAY": ("AFFECTION", "play: dance, sing, wave, bow, a playful shove"),
    "GIFTS": ("AFFECTION", "gifts: she gives the player a gift"),
}

# Stage 3: which group each skill lives in. Built skills are marked in the mod, not here.
GROUP_OF = {
    "COOK": "FOOD", "GIVE_FOOD": "FOOD", "EAT": "FOOD",
    "CHOP": "GATHERING", "FISH": "GATHERING", "PROSPECT": "GATHERING", "HARVEST": "GATHERING",
    "HUNT": "GATHERING",
    "FETCH_ITEM": "ITEMS", "STORE_ITEM": "ITEMS", "GIVE_ITEM": "ITEMS", "TRADE": "ITEMS",
    "SORT_CHEST": "ITEMS",
    "CRAFT": "CRAFTING", "SMELT": "CRAFTING", "REPAIR": "CRAFTING",
    "PLANT": "FARM", "FEED_ANIMALS": "FARM", "BREED_ANIMALS": "FARM", "TEND_ANIMALS": "FARM",
    "FOLLOW": "GOING", "WAIT": "GOING", "STOP": "GOING", "SHOW_ME": "GOING", "GO_HOME": "GOING",
    "FACE_PLAYER": "ATTENTION", "LOOK_THERE": "ATTENTION",
    "SIT": "RESTING", "WATCH_SKY": "RESTING", "BATH": "RESTING", "SLEEP": "RESTING",
    "GUARD": "PROTECTION", "DEFEND_ME": "PROTECTION", "KEEP_WATCH": "PROTECTION",
    "TAKE_SHELTER": "PROTECTION",
    "HUG": "TOUCH", "KISS": "TOUCH", "HOLD_HANDS": "TOUCH", "PET_ANIMAL": "TOUCH",
    "DANCE": "PLAY", "SING": "PLAY", "WAVE": "PLAY", "BOW": "PLAY", "PUNCH_PLAYER": "PLAY",
    "GIVE_GIFT": "GIFTS",
}

NONE = "NONE"
BEYOND = "BEYOND"


def category_of(label):
    """The stage-1 answer for a training label: a skill's category, TALKING or BEYOND."""
    if label == NONE:
        return "TALKING"
    if label == BEYOND:
        return BEYOND
    return GROUPS[GROUP_OF[label]][0]


def groups_in(category):
    return [group for group, (owner, _) in GROUPS.items() if owner == category]


def skills_in(group):
    return [skill for skill, owner in GROUP_OF.items() if owner == group]


def group_criteria(category):
    return {group: GROUPS[group][1] for group in groups_in(category)}


assert all(len(skills_in(group)) <= 5 for group in GROUPS), "a group grew past five skills"
assert all(len(groups_in(category)) <= 5 for category in CATEGORIES), "a category grew past five groups"
