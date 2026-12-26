"""Near-miss pairs for the confusions measured on held-out lines (2026-09-25): the same kind of
sentence, a different skill. The models learn a line of each skill; these teach where one ends and
the next begins (the hard negatives of CLM's mid-training, as data rather than options).

Measured, true -> read: FOLLOW -> WAIT, WAIT -> FOLLOW, STOP -> WAIT, SIT -> SLEEP, LOOK_THERE ->
FACE_PLAYER, GIVE_FOOD -> EAT, and hugs and kisses read as nothing. None of these copies a play line.
"""

CONTRAST = {
    # Going with him, staying put, or ending what she is doing.
    "FOLLOW": [
        "come with me to the well", "stay behind me, we're leaving", "keep up, let's go",
        "walk with me back to camp", "*starts walking* come on, this way", "don't stay here, come along",
        "Sora, with me, we're going to the market", "love, come, I'll lead",
    ],
    "WAIT": [
        "stay here by the well", "don't come, wait for me here", "stay at the camp till I'm back",
        "keep this spot, I'll be back", "*points at the bench* wait there", "don't come along, stay",
        "Sora, stay at the market stall for me", "love, wait here, I'll lead them back",
    ],
    "STOP": [
        "stop walking, that's enough", "stop following me for now", "you can stop chopping",
        "stop, leave it for today", "*raises a hand* stop, it's fine", "stop what you're doing and rest",
        "Sora, stop, we have enough fish", "love, stop, you'll hurt yourself",
    ],
    # Resting: a seat, a bed, the sky, or a bath/shower.
    "SIT": [
        "sit with me a moment", "take a seat on the log", "sit down, your feet must hurt",
        "rest your legs, sit here", "Kagura, sit by the fire with me", "*pats the bench* sit",
        "have a seat in that chair", "pull up a chair and sit down", "sit on the stool for a bit",
        "sit on the stairs with me", "take that chair by the table", "come sit on the couch",
    ],
    "BATH": [
        "go take a shower", "you should take a shower", "let's take a shower",
        "go rinse off in the shower", "the bathroom's free, go take a shower",
        "go wash up in the bathroom", "take a quick shower, you're covered in dust",
        "want to take a shower?",
    ],
    "SLEEP": [
        "go to bed, it's late", "get some sleep in the bed", "lie down and sleep",
        "time to sleep, love", "Kagura, go rest in bed for the night", "*yawns* bedtime, go sleep",
    ],
    "WATCH_SKY": [
        "sit and watch the stars with me", "look up at the night sky with me",
        "lie back with me, the clouds are pretty", "Kagura, watch the sunset by the fire with me",
    ],
    # Where to look: over there, or at him.
    "LOOK_THERE": [
        "look over there, by the trees", "see that on the hill?", "look at the river!",
        "look where I'm pointing", "*points at the ridge* look!", "Hilary, look at that bird",
    ],
    "FACE_PLAYER": [
        "look at me, not over there", "turn to me", "eyes on me, please", "face me when we talk",
        "*touches her cheek* look at me", "Hilary, look at me for a moment",
    ],
    # Food: who eats it, and fetch/bring + count + fruit/food (from kitchen, not gathering).
    "GIVE_FOOD": [
        "I'm hungry, give me some bread", "pass me an apple, I want to eat", "bring me something to eat",
        "hand me some food, I'm starving", "Maret, food for me, please",
        "would you fetch me 4 apples from the kitchen?", "fetch me 5 carrots from the kitchen",
        "bring me 2 apples, I'm starving", "grab me some bread, would you?",
        "love, fetch me 4 baked potatoes?", "*After work* could you bring me 3 cooked salmon?",
        "dude, get me 6 sweet berries", "bring me a melon slice or two",
        "Felix, fetch me 2 pumpkin pies from the kitchen?", "can you grab me 8 apples for the trip?",
        "bring me some cooked fish from the kitchen", "grab me a salmon from the chest",
        "pass me some pork from the kitchen", "can you get me some beef?",
        "fetch me some steak from the kitchen",
    ],
    "EAT": [
        "you eat this apple", "have some bread yourself", "you're hungry too, eat something",
        "eat with me, sit down", "Maret, the food's for you, eat",
        "try this stew I made", "taste this bread", "have a bite of this pie",
        "go on, try a piece of this cake",
    ],
    # Affection she gives back, told as his own action.
    "HUG": [
        "*arms around her*", "*I wrap my arms around her*", "*hug* missed you", "*pulls her into a hug*",
        "*I give her a big hug*",
    ],
    "KISS": [
        "*kisses her*", "*I give her a kiss*", "*kiss* good morning", "*kisses her softly*",
        "*I kiss her cheek* goodnight",
    ],
    # Fetching materials by count (from storage) vs. explicit gathering (chop, mine, harvest).
    "FETCH_ITEM": [
        "fetch me 10 cobblestone from storage", "can you fetch me 16 oak logs?",
        "bring me 2 logs, I need to fix the fence", "grab me 5 iron ingots, would you?",
        "love, could you bring me 20 stone? the wall needs finishing",
        "*Covered in sawdust* fetch me 8 planks, please", "can you get me a stack of cobblestone?",
        "dude, bring me 3 coal for the furnace", "fetch me some wood from the chest",
        "Felix, grab me 4 copper ingots from storage?", "bring me a dozen torches, it's getting dark",
        "can you fetch me 12 glass panes? I'm doing the windows",
        "get me 6 bricks, the chimney is almost done", "*Late evening* could you bring me 10 sticks?",
        "fetch me all the sand we have",
    ],
    "CHOP": [
        "chop me 16 oak logs", "can you cut down 3 trees for wood?",
        "take the axe and fell that birch, I need 10 logs",
    ],
    "PROSPECT": [
        "mine me 10 cobblestone", "go down the mine and dig up 5 iron ore",
    ],
    "HARVEST": [
        "harvest the wheat field, we need 20 wheat", "can you pick the carrots in the garden?",
    ],
}

# Told as his own action, questions, or self-care advice: nothing for her to return or do.
CONTRAST_TALK = [
    "*I sit by the fire*", "*I stretch my arms*", "*I look at the map*", "*I pick up the bucket*",
    "*I laugh*", "*I put my boots on*", "*I read the letter*", "*I sharpen my sword*",
    "*I eat my bread*", "*I lie down on the grass*", "*I look at the sky*", "*I walk to the door*",
    "I'm going to take a shower", "I need to take a shower first", "I'm fixing the bathroom",
    "are you going to take a shower?", "I'm going to sit in this chair for a while",
    "I'm pulling up a chair",
    "make sure you protect yourself first", "stay safe out there, alright?",
    "watch yourself in the dark", "take care of yourself before worrying about me",
    "gear up and keep yourself safe", "you need to look out for yourself too",
]
