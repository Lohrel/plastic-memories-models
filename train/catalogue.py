"""The skill catalogue as the training pipeline sees it: id, criteria text, and seed phrasings.

The criteria text must match SkillId in the mod, because that is what the model reads as its
options at inference time; the mod's own fixture test fails if the two drift apart.

The phrasings come from roleplay.py, which builds them the way players write: a name, a greeting, a
reason, and the request somewhere among it. Scoring against real chat logs (data/play-eval.jsonl)
is what showed the old bare-command seeds were the problem, so that is the number to watch.
"""
import dialogues_actor
import roleplay

# How many phrasings each kind of skill is worth. Talk dominates because two thirds of what players
# type asks for nothing, and the model has to learn that before it learns anything else.
# Room for the indirect requests on top of the generated wrappings, rather than instead of them.
PER_SKILL = 120
TALK = 500

SKILLS = {
    "COOK": ("cook raw food at a furnace and bring the cooked meal to the player", roleplay.requests("COOK", PER_SKILL)),
    "GIVE_FOOD": ("give the player food to eat, from her pack or the kitchen",
                  roleplay.requests("GIVE_FOOD", PER_SKILL)),
    # Sharing a meal is her eating with the player: one skill (2026-09-25 wording study). Two skills'
    # hand-written lines, so a third of the usual wrappings each keeps it near its neighbours' size
    # (208 lines; 374 at full count, beside COOK's 190 and GIVE_FOOD's 175, which it was confused with).
    "EAT": ("eat something herself, alone or together with the player",
            roleplay.requests("EAT", PER_SKILL // 3) + roleplay.requests("SHARE_MEAL", PER_SKILL // 3)
            + dialogues_actor.asked_lines("EAT")),
    "CHOP": ("cut down trees for their wood", roleplay.requests("CHOP", PER_SKILL)),
    "FISH": ("catch fish at a river or lake", roleplay.requests("FISH", PER_SKILL)),
    "PROSPECT": ("mine for ore, stone or coal", roleplay.requests("PROSPECT", PER_SKILL)),
    "HARVEST": ("harvest ripe crops, such as wheat or carrots", roleplay.requests("HARVEST", PER_SKILL)),
    "HUNT": ("hunt animals for meat", roleplay.requests("HUNT", PER_SKILL)),
    "FETCH_ITEM": ("bring the player an item or material they ask for, from storage", roleplay.requests("FETCH_ITEM", PER_SKILL)),
    "STORE_ITEM": ("put items away in a chest", roleplay.requests("STORE_ITEM", PER_SKILL)),
    "GIVE_ITEM": ("give the player something from her own pack", roleplay.requests("GIVE_ITEM", PER_SKILL)),
    "TRADE": ("buy or sell goods, barter, do business", roleplay.requests("TRADE", PER_SKILL)),
    "SORT_CHEST": ("sort or tidy up a chest", roleplay.requests("SORT_CHEST", PER_SKILL)),
    "CRAFT": ("craft or make an item", roleplay.requests("CRAFT", PER_SKILL)),
    "SMELT": ("smelt ore or other things in a furnace", roleplay.requests("SMELT", PER_SKILL)),
    "REPAIR": ("repair a tool, weapon or armour", roleplay.requests("REPAIR", PER_SKILL)),
    "PLANT": ("plant seeds, saplings or crops", roleplay.requests("PLANT", PER_SKILL)),
    "FEED_ANIMALS": ("feed the animals", roleplay.requests("FEED_ANIMALS", PER_SKILL)),
    "BREED_ANIMALS": ("breed animals", roleplay.requests("BREED_ANIMALS", PER_SKILL)),
    "TEND_ANIMALS": ("shear sheep or milk cows", roleplay.requests("TEND_ANIMALS", PER_SKILL)),
    "FOLLOW": ("come along with the player, follow them", roleplay.requests("FOLLOW", PER_SKILL)),
    "WAIT": ("go and wait in a spot, here or over there, and stay until told otherwise", roleplay.requests("WAIT", PER_SKILL)),
    "STOP": ("stop whatever is being done right now", roleplay.requests("STOP", PER_SKILL)),
    "SHOW_ME": ("show the player the way somewhere, lead them to a place", roleplay.requests("SHOW_ME", PER_SKILL)),
    "GO_HOME": ("go back home on her own", roleplay.requests("GO_HOME", PER_SKILL)),
    "FACE_PLAYER": ("turn to face the player, pay attention", roleplay.requests("FACE_PLAYER", PER_SKILL)),
    "LOOK_THERE": ("look at what the player is pointing at", roleplay.requests("LOOK_THERE", PER_SKILL)),
    "SIT": ("sit down, take a seat", roleplay.requests("SIT", PER_SKILL)),
    "WATCH_SKY": ("sit with the player and watch the sky, the sunset or the stars", roleplay.requests("WATCH_SKY", PER_SKILL)),
    "BATH": ("take a bath in nearby water, bathe, wash", roleplay.requests("BATH", PER_SKILL)),
    "SLEEP": ("go to sleep, go to bed", roleplay.requests("SLEEP", PER_SKILL)),
    "GUARD": ("stand guard over a place: here, the house, the village", roleplay.requests("GUARD", PER_SKILL)),
    "DEFEND_ME": ("fight off whatever attacks the player", roleplay.requests("DEFEND_ME", PER_SKILL)),
    "KEEP_WATCH": ("keep watch while the player rests, and warn them of danger", roleplay.requests("KEEP_WATCH", PER_SKILL)),
    "TAKE_SHELTER": ("get indoors or somewhere safe", roleplay.requests("TAKE_SHELTER", PER_SKILL)),
    "HUG": ("hug the player, or hug them back", roleplay.requests("HUG", PER_SKILL)),
    "KISS": ("kiss the player, or kiss them back", roleplay.requests("KISS", PER_SKILL)),
    "HOLD_HANDS": ("hold the player's hand, or take the hand they offer", roleplay.requests("HOLD_HANDS", PER_SKILL)),
    "PET_ANIMAL": ("pet or stroke an animal, a dog, a cat", roleplay.requests("PET_ANIMAL", PER_SKILL)),
    "DANCE": ("dance, celebrate", roleplay.requests("DANCE", PER_SKILL)),
    "SING": ("sing a song", roleplay.requests("SING", PER_SKILL)),
    "PUNCH_PLAYER": ("hit or punch the player who asked", roleplay.requests("PUNCH_PLAYER", PER_SKILL)),
    "GIVE_GIFT": ("give the player a gift, such as a flower", roleplay.requests("GIVE_GIFT", PER_SKILL)),
    # "How are you?" is conversation: the reply answers it (SHOW_MOOD folded in, 2026-09-25, a third of a
    # skill's wrappings: at full count its one pattern was 14% of all talk). So is "wave
    # at me": gestures come from her reply (ADR 024 in the mod), and she answers with a wave. WAVE and
    # BOW bring their written lines and cores, 119 in all (a count of 0 adds no generated wrappings but
    # the name or greeting put before about half the indirect lines).
    "NONE": ("nothing is asked of her: greetings, small talk, questions about her or the world, hints, or "
             "the player telling what they themselves are doing or will do",
             roleplay.talk(TALK) + roleplay.requests("SHOW_MOOD", PER_SKILL // 3) + dialogues_actor.own_lines()
             + roleplay.requests("WAVE", 0) + roleplay.requests("BOW", 0)),
}

# Who acts (dialogues_actor.py): each activity asked of her, beside the player's own plans in NONE.
for _skill in dict.fromkeys(list(dialogues_actor.ACTIVITIES) + list(dialogues_actor.TOGETHER_IS.values())):
    if _skill in SKILLS and _skill != "EAT":
        SKILLS[_skill] = (SKILLS[_skill][0], SKILLS[_skill][1] + dialogues_actor.asked_lines(_skill))

# Requests for what no villager could do. Not a skill: the category stage's way out (ADR 014).
BEYOND = roleplay.beyond(PER_SKILL)

# "i'm starving" sits in NONE on purpose: a hint is not an order (docs/SKILLS.md).
