"""Utterances shaped like roleplay, rather than like commands.

The first catalogue was a phrasebook: "chop wood", "follow me", "cook dinner". Play showed what
people actually type — a name, a greeting, an explanation, and the request somewhere in the middle
of it, with typos — and that two thirds of lines ask for nothing at all. A model trained on bare
commands learns to spot keywords, so "hello" reads as a request to wave and "Hey, follow me, I want
to show you something" reads as nothing.

Everything here is built from parts so the request can sit anywhere in a sentence, and so the words
that matter ("food", "wait", "follow") appear just as often in lines that ask for nothing.
"""
import random

# Names players actually used, plus a few, so a vocative is normal rather than a surprise.
VOCATIVES = ["", "", "", "Kagura, ", "Evangelia, ", "Maret, ", "Juliette, ", "Roxani, ",
             "hey ", "hey, ", "excuse me, ", "listen, "]
OPENERS = ["", "", "", "", "hello, ", "hi, ", "hey there, ", "good morning, ", "good evening, ",
           "sorry to bother you, ", "quick question, ", "so, "]
# Only forms that take a bare imperative. "Would you mind" needs a gerund and would produce
# "would you mind follow me", which is not English and translates into seven more languages of it.
HEDGES = ["", "", "", "can you ", "could you ", "would you ", "will you ", "please ",
          "i need you to ", "do you think you could ", "be a dear and "]
TRAILERS = ["", "", "", "", " please", ", please", ", if you don't mind", ", would you?",
            ", i'd appreciate it", " for me", ", i'll wait here", ", it's important",
            "? i'm exhausted", ", thanks", "..."]
# Something true about the moment, which is how a request usually arrives.
CONTEXT = [
    "i've been walking all day", "it's getting dark", "i'm tired", "my feet are killing me",
    "i brought you something", "i want to show you something", "we should get moving",
    "the road was long", "i just got here", "it's freezing out here", "i have a long way to go",
    "the others are waiting", "i haven't slept", "look at the state of me",
]

# The request itself, in several shapes per skill. No punctuation or politeness: that gets added.
CORES = {
    "GIVE_FOOD": [
        "give me something to eat", "bring me some food", "spare me some food",
        "hand me whatever food you have", "get me something to eat", "share some of your food",
        "pass me some bread", "find me something to eat", "bring me a meal",
    ],
    "COOK": [
        "cook me something", "cook us a meal", "roast this meat", "put something on the fire",
        "make me a hot meal", "grill something for us", "cook this over the furnace",
        "prepare something warm", "get the furnace going and cook something",
    ],
    "CHOP": [
        "chop some wood", "cut down a tree", "get me some logs", "fetch some firewood",
        "gather timber for me", "bring me wood for the fire", "take the axe and get logs",
    ],
    "FISH": [
        "catch us some fish", "go fishing", "see if anything is biting", "get us a fish or two",
        "take the rod down to the water", "fish for our supper",
    ],
    "FOLLOW": [
        "follow me", "come with me", "walk with me", "come along", "stay close to me",
        "come this way", "keep up with me", "come see this",
    ],
    "WAIT": [
        "wait here", "stay here", "stay put", "hold this spot", "don't follow me",
        "stop where you are", "stay right there", "wait for me here",
    ],
    "FACE_PLAYER": [
        "look at me", "look here", "face me", "pay attention", "listen to me", "eyes on me",
        "turn around and look",
    ],
    "SIT": [
        "sit down", "sit here", "sit with me", "take a seat", "rest here a while",
        "sit down next to me", "settle down here", "get off your feet",
    ],
    "HUG": ["hug me", "give me a hug", "come here for a hug", "hold me", "let me hug you"],
    "KISS": ["kiss me", "give me a kiss", "come here and kiss me"],
    "DANCE": ["dance for me", "dance with me", "show me a dance", "let's celebrate"],
    "PUNCH_PLAYER": ["punch me", "hit me", "spar with me", "give me your best shot", "fight me"],
    "WAVE": ["wave at me", "wave to them", "give them a wave", "wave back"],
    "SHOW_MOOD": ["tell me how you feel", "tell me what's on your mind", "say how you are"],
}

# Requests already shaped as questions. These take no hedge: "can you do you have any food" is not
# something anybody says.
ASKED = {
    "GIVE_FOOD": ["do you have any food", "have you got anything to eat",
                  "is there anything to eat around here", "could i have something to eat",
                  "any chance of some food"],
    "COOK": ["could you cook something", "any chance of a hot meal",
             "is there anything you could cook"],
    "FISH": ["could you catch us something", "is anything biting today"],
    "FOLLOW": ["will you come with me", "are you coming"],
    "SIT": ["will you sit with me", "why don't you sit down"],
    "SHOW_MOOD": ["how are you feeling", "what's on your mind", "are you alright",
                  "how are you holding up", "how are you today"],
    "HUG": ["can i have a hug", "could i hug you"],
    "DANCE": ["will you dance with me", "do you dance"],
}

# Lines that ask for nothing. Most of roleplay is this, so most of the corpus is too.
TALK = [
    # Greetings and farewells: the commonest thing anyone types, and the easiest to mistake.
    "hello", "hi", "hey", "hello there", "good morning", "good evening", "greetings",
    "hi again", "morning", "evening", "goodbye", "see you later",
    "i'll be back later", "take care", "until next time", "sleep well",
    # Questions about the world, the NPC and the player.
    "who are you", "what is your name", "where are we", "what is this village called",
    "how long have you lived here", "do you know the blacksmith", "where is the tavern",
    "which way to the market", "what do you do around here", "are you the farmer",
    "how old are you", "do you have family", "what do you think of me",
    "do you like my clothes", "what colour are your eyes",
    "have you heard the stories about the woods", "do you know anyone by that name",
    "is this place far from the capital", "do you like apples", "what happened here",
    "is it always this cold",
    "did you hear that", "what was that noise", "do you believe the stories",
    # Statements, narration and small talk.
    "the sky is clear today", "it's a lovely evening", "that was a long walk",
    "my favourite colour is black", "i'm from the valley", "i came from the mountains",
    "i had a meeting with bureaucrats today", "i've been travelling for weeks",
    "i brought you a present", "this bell came from a temple", "the priest gave it to me",
    "i'm the lord of this valley", "i own land to the south", "your village is beautiful",
    "the harvest looks good this year", "your garden is lovely",
    # The trap: skill words in lines that ask for nothing.
    "i can't wait to see the village", "the food here is wonderful",
    "do you follow the old gods", "my brother follows the river north",
    "i sat here yesterday and watched the rain", "she cooks better than anyone i know",
    "we danced at the festival last spring", "i hugged my sister goodbye this morning",
    "someone punched a hole in that wall", "the wood here is good for building",
    "there are fish in that river", "i'm giving food to the orphans",
    "i'm cooking supper for my family tonight", "i'm chopping wood for my own fire",
    "he waited for me all night", "they sit by the well every evening",
    # Apologies, thanks, feelings.
    "i'm sorry", "i didn't mean to scare you", "forgive me", "thank you", "thank you so much",
    "that's very kind of you", "i appreciate it", "i wish things were better for you",
    "you seem tired", "you look happy today", "don't be like that", "i understand",
    # Fragments and follow-ups, which arrive constantly mid-conversation.
    "really?", "and then?", "why?", "who?", "spirits?", "is that so",
    "go on", "tell me more", "i see", "of course", "no", "yes", "maybe", "alright",
    "that's not what i meant", "you sure?", "wait, what?",
    # Noise. A player leaning on the keyboard is not asking for anything.
    "asdf", "qwerty", "kjhkjh", "aaaa", "lol", "xd", "...", "wooo", "heh",
]


def _noisy(text, rng):
    """How people really type: lowercase, missing apostrophes, the odd stretched vowel."""
    roll = rng.random()
    if roll < 0.10:
        text = text.replace("'", "")
    if roll > 0.93:
        text = text.replace("really", "reeeally").replace("very", "veeery")
    if rng.random() < 0.12 and not text.endswith("?"):
        text = text + "!"
    return text


def requests(skill, count, seed=0):
    """Request phrasings for one skill, wrapped the way players wrap them."""
    rng = random.Random(hash(skill) ^ seed)
    cores = CORES[skill]
    asked = ASKED.get(skill, [])
    phrasings = set()
    # The bare request still matters: plenty of lines really are two words.
    phrasings.update(cores)
    phrasings.update(asked)
    while len(phrasings) < count:
        if asked and rng.random() < 0.25:
            # A question asks for itself; it only takes a name or a greeting in front.
            phrasings.add(_noisy(" ".join(
                (rng.choice(VOCATIVES) + rng.choice(OPENERS) + rng.choice(asked)
                 + ("?" if rng.random() < 0.6 else "")).split()), rng))
            continue
        core = rng.choice(cores)
        shape = rng.random()
        if shape < 0.30:
            line = rng.choice(VOCATIVES) + rng.choice(HEDGES) + core + rng.choice(TRAILERS)
        elif shape < 0.55:
            line = rng.choice(OPENERS) + rng.choice(HEDGES) + core + rng.choice(TRAILERS)
        elif shape < 0.75:
            # The request after the reason for it, which is the commonest shape in play.
            line = rng.choice(CONTEXT) + ", " + rng.choice(HEDGES) + core
        elif shape < 0.90:
            # And the reason after the request.
            line = rng.choice(HEDGES) + core + ", " + rng.choice(CONTEXT)
        else:
            # Greeting, small talk, then the request: the shape that was missed entirely.
            line = (rng.choice(VOCATIVES) + rng.choice(OPENERS) + rng.choice(CONTEXT) + ". "
                    + rng.choice(HEDGES) + core + rng.choice(TRAILERS))
        phrasings.add(_noisy(" ".join(line.split()), rng))
    return sorted(phrasings)


def talk(count, seed=0):
    """Lines that ask for nothing, including questions built the way players ask them."""
    rng = random.Random(seed)
    phrasings = set(TALK)
    while len(phrasings) < count:
        base = rng.choice(TALK)
        shape = rng.random()
        if shape < 0.35:
            line = rng.choice(VOCATIVES) + base
        elif shape < 0.6:
            line = rng.choice(OPENERS) + base
        elif shape < 0.8:
            line = base + ", " + rng.choice(TALK)
        else:
            line = rng.choice(CONTEXT) + ", " + base
        phrasings.add(_noisy(" ".join(line.split()), rng))
    return sorted(phrasings)
