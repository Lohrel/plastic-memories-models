"""The skill catalogue as the training pipeline sees it: id, criteria text, and seed phrasings.

The criteria text must match SkillId in the mod, because that is what the model reads as its
options at inference time; the mod's own fixture test fails if the two drift apart.

The phrasings come from roleplay.py, which builds them the way players write: a name, a greeting, a
reason, and the request somewhere among it. Scoring against real chat logs (data/play-eval.jsonl)
is what showed the old bare-command seeds were the problem, so that is the number to watch.
"""
import roleplay

# How many phrasings each kind of skill is worth. Talk dominates because two thirds of what players
# type asks for nothing, and the model has to learn that before it learns anything else.
PER_SKILL = 90
TALK = 500

SKILLS = {
    "COOK": ('cook raw food at a furnace and bring the cooked meal to the player', roleplay.requests("COOK", PER_SKILL)),
    "GIVE_FOOD": ('give the player food, fetching it from a nearby chest if they carry none', roleplay.requests("GIVE_FOOD", PER_SKILL)),
    "CHOP": ('cut down trees, gather wood or logs', roleplay.requests("CHOP", PER_SKILL)),
    "FISH": ('catch fish at a river or lake', roleplay.requests("FISH", PER_SKILL)),
    "FOLLOW": ('come along with the player, follow them', roleplay.requests("FOLLOW", PER_SKILL)),
    "WAIT": ('stay here, stop following, wait in this spot', roleplay.requests("WAIT", PER_SKILL)),
    "FACE_PLAYER": ('turn to face the player, pay attention', roleplay.requests("FACE_PLAYER", PER_SKILL)),
    "WAVE": ('wave or greet the player', roleplay.requests("WAVE", PER_SKILL)),
    "HUG": ('hug the player', roleplay.requests("HUG", PER_SKILL)),
    "KISS": ('kiss the player', roleplay.requests("KISS", PER_SKILL)),
    "DANCE": ('dance, celebrate', roleplay.requests("DANCE", PER_SKILL)),
    "PUNCH_PLAYER": ('hit or punch the player who asked', roleplay.requests("PUNCH_PLAYER", PER_SKILL)),
    "SIT": ('sit down, take a seat', roleplay.requests("SIT", PER_SKILL)),
    "SHOW_MOOD": ('say plainly how they feel right now', roleplay.requests("SHOW_MOOD", PER_SKILL)),
    "HARVEST": ('farm: harvest crops, wheat, or replant a field', ['harvest the wheat', 'go work the field', 'can you farm today', 'collect the crops please', 'tend the farm', 'gather the harvest']),
    "HUNT": ('hunt animals for meat', ['go hunt something', 'get me some meat', 'hunt a boar', 'bring back game']),
    "PROSPECT": ('mine for ore, stone or coal', ['go mine some iron', 'dig for ore', 'can you mine coal', 'bring me ore']),
    "GUARD": ('stand watch, defend the village, keep lookout', ['keep watch tonight', 'guard the village', 'defend this place', 'stand guard here']),
    "GO_HOME": ('go back home, go to bed, rest', ['go home', 'go to bed', 'you should rest', 'head back home', 'get some sleep']),
    "GIVE_ITEM": ('give the player something they are carrying', ['give me that', 'hand it over please', 'can you share some of that', 'pass me one']),
    "TRADE": ('buy or sell goods, barter, do business', ['i want to trade', "let's do business", 'can i buy something', 'sell me your wheat']),
    "NONE": ('no work is being asked for: greetings, small talk, questions, or the player describing their own actions', roleplay.talk(TALK)),
}

# "i'm starving" sits in NONE on purpose: a hint is not an order (docs/SKILLS.md).
