"""Who acts: the same activity told as the player's own plan (nothing asked of her) and asked of her.

Play showed the models reading "I'm going to take a bath" as a request for a bath, all three stages
certain of it: every example they had of a bath was one asked for. These pairs differ in who does it
and little else, so the difference is what the models have to learn.

The play line's own words are left out on purpose ("I'm going to take a bath": BATH's activities are
washing up, bathing in the hot spring, getting clean): whether the lesson carries over to them is what
the play set then measures.
"""

# Activities, as a verb phrase the player could use of themselves or ask her to do.
ACTIVITIES = {
    "BATH": ["wash up in the river", "bathe in the hot spring", "get clean in the lake"],
    "CHOP": ["chop some wood", "cut down that oak", "cut some logs"],
    "FISH": ["fish in the stream", "catch some trout", "fish off the dock"],
    "COOK": ["cook the chicken", "roast some meat", "make dinner"],
    "EAT": ["eat something", "have a bite", "eat the bread"],
    "SLEEP": ["go to bed", "get some sleep", "take a nap"],
    "SIT": ["sit down for a bit", "sit on the bench", "take a seat by the fire"],
    "WATCH_SKY": ["watch the sunset", "look at the stars", "watch the clouds"],
    "DANCE": ["dance a little", "dance by the fire", "do a victory dance"],
    "SING": ["sing a song", "sing by the campfire", "sing something"],
    "HARVEST": ["harvest the wheat", "pick the carrots", "gather the crops"],
    "HUNT": ["hunt some deer", "go hunting", "hunt a few rabbits"],
    "PROSPECT": ["mine some iron", "dig for coal", "go mining"],
    "PLANT": ["plant the seeds", "plant some saplings", "sow the field"],
    "FEED_ANIMALS": ["feed the chickens", "feed the cows", "give the horses hay"],
    "CRAFT": ["craft a new pickaxe", "make some torches", "build a chest"],
    "SMELT": ["smelt the iron", "melt the ore", "make some glass"],
    "REPAIR": ["fix my sword", "repair the armor", "mend the fishing rod"],
    "STORE_ITEM": ["put the logs in the chest", "store the ore", "put the food away"],
    "SORT_CHEST": ["sort the chests", "tidy up the storage", "organize the chest"],
    "PET_ANIMAL": ["pet the dog", "pet the cat", "stroke the horse"],
    "GO_HOME": ["head home", "go back home", "go home early"],
    "TRADE": ["trade with the merchant", "sell the wheat", "buy some bread"],
    "TEND_ANIMALS": ["shear the sheep", "milk the cow", "shear the lambs"],
}

# The player's own plan: nothing asked of her.
OWN = [
    "I'm about to {}", "I think I'll {} now", "I'll {} later", "gonna {} real quick",
    "*I go to {}*", "brb, I have to {}", "I'm going to {} first, then we talk",
]
# Asked of her, alone or with him.
ASKED = [
    "you should {}", "let's {} together", "can you {} for me?", "love, {}, please",
    "we should {}, come on", "would you {}?",
]

NAMES = ["Nadia", "Hilary", "Kagura", "Sora", "Maret", "Zlate", "Miriam"]

# Asked along, some activities become another skill: going home together is the player leading her
# home, FOLLOW; GO_HOME is her going home on her own (LABELS.md).
TOGETHER = {"let's {} together", "we should {}, come on"}
TOGETHER_IS = {"GO_HOME": "FOLLOW"}


def _own(template, phrase):
    """The player's own plan: "*I go to {}*" of "go hunting" is "*I go hunting*", not "*I go to go hunting*"."""
    if template == "*I go to {}*" and phrase.startswith("go "):
        return "*I " + phrase + "*"
    return template.format(phrase)


def own_lines():
    lines = []
    for skill, phrases in ACTIVITIES.items():
        for index, phrase in enumerate(phrases):
            for template in OWN[index::len(phrases)] + OWN[:1]:
                lines.append(_own(template, phrase))
    return sorted(set(lines))


def _keeps(template, source, moved_here):
    """Whether this asked template is made for this activity skill here.

    @param moved_here the activity belongs to another skill, and only its "together" lines come here
    """
    together = template in TOGETHER
    if moved_here:
        return together
    return not (together and source in TOGETHER_IS)


def asked_lines(skill):
    lines = []
    moved_from = [other for other, becomes in TOGETHER_IS.items() if becomes == skill]
    for source, moved_here in [(skill, False)] + [(other, True) for other in moved_from]:
        for index, phrase in enumerate(ACTIVITIES.get(source, [])):
            for number, template in enumerate(ASKED):
                if not _keeps(template, source, moved_here):
                    continue
                line = template.format(phrase)
                if (index + number) % 3 == 0:
                    line = NAMES[(index + number) % len(NAMES)] + ", " + line
                lines.append(line)
    return sorted(set(lines))
