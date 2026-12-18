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
import re
import zlib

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
        "chop some wood", "cut down a tree", "take the axe and get logs", "cut some logs for me",
        "fell that tree", "chop down the oak by the house",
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
        "stay right there", "wait for me here", "wait there", "wait over there",
        "go wait by the door", "stay over there", "wait for me by the well",
    ],
    # Stopping ends what they are doing, where they are; waiting keeps them somewhere.
    "STOP": [
        "stop", "stop that", "stop it", "stop following me",
        "cut it out", "you can stop now", "stop what you're doing",
        "stop right there", "stop chopping", "stop fishing", "stop cooking",
        "never mind the wood", "forget the fish", "never mind the food", "forget the firewood",
        "you can stop cooking now", "leave the wood",
    ],
    "BATH": [
        "take a bath", "go take a bath", "have a bath", "go wash up", "wash yourself",
        "take a bath with me", "let's take a bath", "bathe in the fountain", "go get cleaned up",
        "get in the water and wash", "we should take a bath", "go bathe in the pond",
    ],
    "LOOK_THERE": [
        "look at that", "look over there", "look there", "check that out", "look at this",
        "see that over there", "look up there", "look at that bird", "look behind you",
        "look at the mountain", "look at the view",
    ],
    "WATCH_SKY": [
        "watch the sunset with me", "let's watch the stars", "sit and watch the sky with me",
        "look at the stars with me", "watch the clouds with me", "let's watch the sunrise",
        "stargaze with me", "come watch the moon with me", "let's sit and watch the clouds",
    ],
    "PET_ANIMAL": [
        "pet my dog", "pet the cat", "say hi to my dog", "give the dog a pat", "stroke the sheep",
        "go pet the horse", "say hello to my wolf", "scratch his ears", "pet him", "pet the puppy",
    ],
    "SHOW_ME": [
        "show me the way to the blacksmith", "take me to the library", "lead me to the church",
        "show me around", "show me where the butcher is", "take me to your house", "lead the way",
        "show me the way", "guide me to the farm", "give me a tour of the village",
        "show me where you live", "take me to the square",
    ],
    "SHARE_MEAL": [
        "eat with me", "let's eat together", "have dinner with me", "join me for lunch",
        "sit and eat with me", "share a meal with me", "come have breakfast with me",
        "let's have supper together", "eat something with me",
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
    "GIVE_FOOD": ["do you have any food", "have you got anything to eat", "could i have something to eat",
                  "any chance of some food"],
    "COOK": ["could you cook something", "any chance of a hot meal",
             "is there anything you could cook"],
    "FISH": ["could you catch us something"],
    "FOLLOW": ["will you come with me", "are you coming"],
    "SIT": ["will you sit with me", "why don't you sit down"],
    "SHOW_MOOD": ["how are you feeling", "what's on your mind", "are you alright",
                  "how are you holding up", "how are you today"],
    "HUG": ["can i have a hug", "could i hug you"],
    "BATH": ["want to take a bath", "shall we take a bath", "how about a bath"],
    "WATCH_SKY": ["want to watch the sunset", "shall we watch the stars", "want to watch the clouds"],
    "PET_ANIMAL": ["do you want to pet my dog", "wanna pet the cat", "want to say hi to my dog"],
    "SHOW_ME": ["can you show me where the smith is", "could you take me to the market",
                "will you show me around"],
    "SHARE_MEAL": ["will you eat with me", "want to have lunch together", "shall we eat together"],
    "LOOK_THERE": ["do you see that", "can you see that over there"],
    "DANCE": ["will you dance with me"],
}

# The skills the NPC recognises but cannot do yet (ADR 014): seeded the same way, so a request for
# one lands on it rather than on the nearest skill she can do.
CORES.update({
    "EAT": ["eat something", "have something to eat", "go eat", "eat your lunch", "have a bite",
            "grab a snack for yourself", "eat before we go", "finish your food"],
    "PROSPECT": ["mine some iron", "dig for ore", "mine coal for me", "go down the mine",
                 "dig out some copper", "mine that vein"],
    "HARVEST": ["harvest the wheat", "bring in the crops", "pick the carrots", "collect the potatoes",
                "reap the field", "gather the harvest", "pick the pumpkins"],
    "HUNT": ["hunt a deer", "go hunting", "hunt some pigs for meat", "hunt for game", "hunt some rabbits",
             "kill a pig for meat", "go kill a cow for dinner"],
    "FETCH_ITEM": ["bring me the iron from the chest", "get my pickaxe from the chest", "fetch the torches",
                   "bring me some string from storage", "get the map from my house", "grab me a bucket from the chest",
                   "bring me my sword", "fetch the redstone from the barrel", "get me some stone", "find diamonds in the cave",
                   "get me some logs", "gather timber for me", "fetch some firewood", "bring me wood for the fire",
                   "get me some wool"],
    "STORE_ITEM": ["put this in the chest", "store these logs", "put the wood away", "stash this in the barrel",
                   "take these to storage", "put my things in the chest at home", "store the ore"],
    "GIVE_ITEM": ["give me that", "hand it over", "pass me that", "give me what you're holding",
                  "let me have one of those", "toss me that"],
    "TRADE": ["trade with me", "let's make a deal", "sell me some bread", "i want to buy your wheat",
              "let's barter", "buy these from me"],
    "SORT_CHEST": ["sort the chest", "organise the storage", "tidy up the chests", "clean up this chest",
                   "put everything in order", "sort out the barrels"],
    "CRAFT": ["craft me a pickaxe", "make me a bed", "build me a crafting table", "make some torches",
              "craft a bucket", "make me a pair of boots", "put together a fishing rod"],
    "SMELT": ["smelt this iron", "smelt the ore", "make glass from the sand", "turn this ore into ingots",
              "put the gold in the furnace", "smelt some stone"],
    "REPAIR": ["repair my sword", "fix my pickaxe", "mend this armour", "fix my tools", "repair the bow"],
    "PLANT": ["plant the seeds", "plant some wheat", "sow the field", "plant a sapling", "plant potatoes here",
              "put the carrots in the ground"],
    "FEED_ANIMALS": ["feed the chickens", "feed the cows", "give the sheep some wheat", "feed the animals",
                     "feed the horses", "throw some seeds to the chickens"],
    "BREED_ANIMALS": ["breed the cows", "breed some more sheep", "get the pigs to breed", "breed the chickens",
                      "make more animals"],
    "TEND_ANIMALS": ["shear the sheep", "milk the cow", "fill this bucket with milk",
                     "shear them for wool"],
    "GO_HOME": ["go home", "head back home", "go back to your house", "get yourself home", "return home"],
    "SLEEP": ["go to sleep", "go to bed", "get some sleep", "take a nap", "get some rest in bed",
              "sleep it off"],
    "GUARD": ["guard the house", "stand guard here", "protect the village", "watch the gate",
              "guard this spot", "keep the farm safe"],
    "DEFEND_ME": ["protect me", "defend me", "fight them off", "cover me", "keep them away from me",
                  "drown that zombie in the lake",
                  "help me fight", "watch my back"],
    "KEEP_WATCH": ["keep watch", "keep an eye out", "watch while i sleep", "tell me if anything comes",
                   "stay on lookout", "warn me if you see zombies"],
    "TAKE_SHELTER": ["get inside", "take cover", "hide in the house", "get somewhere safe",
                     "find shelter", "get out of the rain"],
    "HOLD_HANDS": ["hold my hand", "take my hand", "give me your hand", "let's hold hands", "walk hand in hand with me"],
    "SING": ["sing for me", "sing a song", "sing me something", "sing me to sleep", "hum a tune", "sing with me"],
    "BOW": ["bow", "take a bow", "bow to the lord", "curtsy", "bow to me", "give a little bow"],
    "GIVE_GIFT": ["give me a present", "bring me a flower", "surprise me with a gift", "get me something nice",
                  "pick me a flower"],
})
ASKED.update({
    "CRAFT": ["could you make me a shield", "can you craft a bed"],
    "SING": ["will you sing for me"],
    "HOLD_HANDS": ["can i hold your hand", "will you hold my hand"],
    "TRADE": ["would you trade with me"],
    "SLEEP": ["shouldn't you be in bed", "why don't you get some sleep"],
    "KEEP_WATCH": ["could you keep watch tonight"],
})
INDIRECT_MORE = {
    "EAT": ["you look pale, you really should eat something", "*pushes a plate towards you* go on, it's yours",
            "don't skip lunch again, eat", "we have a long walk ahead, eat something first"],
    "PROSPECT": ["we're out of iron... think you could dig some up?", "the cave down there must be full of coal, fancy mining?",
                 "i need copper for the lightning rod, could you mine some?"],
    "HARVEST": ["the wheat's golden already, would you bring it in?", "the carrots are ready, mind picking them?",
                "*looks at the field* it's harvest time, want to help?"],
    "HUNT": ["we're out of meat, fancy going hunting?",
             ],
    "FETCH_ITEM": ["i left my pickaxe in the chest by the door, would you bring it?",
                   "*points at the barrel* there should be torches in there, mind getting some?",
                   "we need the saddle from storage, could you fetch it?",
                   "could you bring me the iron from the chest", "can you get my bow",
                   "we're out of planks, do you mind getting us some wood?",
                   "the woodpile is almost empty... could you take care of it?",
                   "the fire won't last the night unless someone gets wood... would you?",
                   "i need timber for the new fence, think you could help with that?",
                   "*shivers* we'll need more firewood before nightfall, would you get some?",
                   "*points at the trees* those birches would make good firewood, want to bring some?"],
    "STORE_ITEM": ["my pockets are full, would you put this in the chest?", "*drops the logs* these go in storage, please",
                   "could you take the ore home and put it away?"],
    "GIVE_ITEM": ["that sword you're holding... could i have it?", "you've got two of those, spare me one?"],
    "TRADE": ["i'll give you wheat for that bread, deal?"],
    "SORT_CHEST": ["the storage is a mess, would you sort it out?", "*opens the chest* i can't find anything in here, tidy it?"],
    "CRAFT": ["my pickaxe broke, could you make me a new one?", "we need a bed for the guest room, would you craft one?",
              "*hands over the planks* a crafting table would be nice"],
    "SMELT": ["i brought back iron ore, would you smelt it?", "the furnace is free, mind turning this sand into glass?"],
    "REPAIR": ["my sword is almost broken, could you fix it?", "*shows the cracked shield* think you can mend this?"],
    "PLANT": ["the field's bare, would you plant some wheat?", "*hands over saplings* the hill could use some trees"],
    "FEED_ANIMALS": ["the chickens look hungry, would you feed them?", "the cows haven't eaten all day, mind feeding them?"],
    "BREED_ANIMALS": ["we only have two sheep, could you breed more?", "a few more cows would be nice, breed them?"],
    "TEND_ANIMALS": ["i need wool for a bed, would you shear the sheep?", "*hands you a bucket* the cow needs milking"],
    "GO_HOME": ["it's getting late, you should head home", "*yawns* time for you to get back to your house",
                "your family must be worried, go on home"],
    "SLEEP": ["you look exhausted, go get some sleep", "it's past midnight, off to bed with you",
              "*tucks in the blanket* rest, you need it"],
    "GUARD": ["i'm leaving for a while, would you watch over the house?", "raiders were seen nearby, keep the village safe?",
              "stand by the gate tonight, please"],
    "DEFEND_ME": ["zombies! help me!", "*draws sword* there are too many of them, back me up!",
                  "if anything attacks me, don't let it hurt me"],
    "KEEP_WATCH": ["i'm going to sleep, wake me if anything comes", "keep your eyes open while i mine",
                   "*lies down by the fire* you take first watch"],
    "TAKE_SHELTER": ["a storm is coming, get indoors!", "*hears an explosion* get inside, quick!",
                     "the rain is getting heavy, let's find cover"],
    "HOLD_HANDS": ["*reaches out* take my hand?", "the path is slippery, hold on to me", "walk with me hand in hand?"],
    "SING": ["it's so quiet tonight... sing something?", "your voice is lovely, i'd love a song",
             "*strums a lute* join in?"],
    "BOW": ["the king is here, show some respect and bow", "*gestures at the lord* a bow would be proper",
            "the audience is clapping, take a bow!"],
    "GIVE_GIFT": ["a flower from you would make my day",
                  "*holds out hand* no present for me?"],
}
INDIRECT_ANCHOR_PLACEHOLDER = None

# Requests made indirectly: a wish, a suggestion or an invitation aimed at the NPC, often inside a
# bit of narration. Players ask like this constantly and the bare commands above never taught it.
# Every one of these still asks the NPC for something; a hint with no invitation in it ("i'm
# starving") is not an order and lives in TALK and HINTS below (docs/SKILLS.md).
INDIRECT = {
    "COOK": [
        "*sets the rabbit on the table* think you could do something with this?",
        "it would be lovely to have a hot meal tonight, if you don't mind cooking",
        "i brought back some fish... fancy grilling it for us?",
        "*rubs hands* how about something warm from the furnace?",
        "we've got raw pork in the chest, i'd love it if you cooked it",
        "what do you say to roasting that mutton for dinner?",
        "i'm hopeless at cooking, would you mind taking care of supper?",
        "*hands over the meat* your cooking is so much better than mine",
        "any chance you could put the potatoes on the fire?",
        "why don't you cook up the salmon we caught",
        "i was hoping you'd make us something tonight",
    ],
    "GIVE_FOOD": [
        "*stomach growls* you wouldn't happen to have a bite to spare?",
        "i haven't eaten since morning... could you spare something?",
        "if there's any bread left, i'd really appreciate some",
        "*looks at your basket* is that food? mind sharing a little?",
        "i'd love an apple if you have one",
        "would it be too much to ask for something to eat?",
        "do you think there's anything in the chest you could bring me?",
        "i could really use something to eat right now, if you have anything",
        "hand me a snack for the road?",
        "*sits down, exhausted* anything to eat around here you could get me?",
    ],
    "CHOP": [
        "i'd love it if you could fell that oak by the house",
        "how about cutting a few logs while i fix the roof?",
        "winter's coming, it would help a lot if you chopped some wood",
        "why don't you grab the axe and get us some logs",
    ],
    "FISH": [
        "the river looks full of fish today, fancy trying your luck?",
        "*hands you the rod* want to catch us dinner?",
        "i'd love some fresh fish for supper, would you go?",
        "how about spending the afternoon fishing for us?",
        "we're running low on food, maybe you could catch something at the lake?",
        "want to go fishing at the lake together?",
        "it's a perfect day for fishing, would you catch a few?",
        "*looks at the water* bet you could pull a salmon out of there, go on",
        "why don't you take the rod down to the river",
        "could we have fish tonight? you're the better angler",
    ],
    "FOLLOW": [
        "*opens the door* come on, there's something you have to see",
        "i'm heading to the mines, i'd feel safer with you beside me",
        "stick with me, it's dangerous out here",
        "how about joining me on the walk to the village?",
        "i'd love the company on the road, will you come?",
        "*waves you over* this way, hurry",
        "i found something strange in the woods, come with me and look",
        "we should get going, keep close",
        "i don't want to go alone, would you come with me?",
        "let's go, we have a long way ahead of us",
        "*grabs the lantern* ready? i'll lead the way, stay behind me",
    ],
    "WAIT": [
        "could you hang on here a moment? i'll be right back",
        "*points at the bench* stay by the fountain for me, i won't be long",
        "i need to go in alone, would you wait outside?",
        "keep an eye on the cart and don't move until i'm back",
        "hold on right there, i'll come find you",
        "i'd feel better if you waited here where it's safe",
        "*gestures at the gate* wait for me over there",
        "don't go anywhere, i'll be back in a minute",
        "stay by the tree while i check the cave",
        "would you mind waiting here for a bit?",
    ],
    "STOP": [
        "hey, hey, that's enough, you can put that down",
        "actually, forget about the wood, it's fine",
        "*raises a hand* no need to keep going, really",
        "you've done plenty, you can stop now",
        "never mind the fishing, let's call it a day",
        "okay, okay, cut it out, i get it",
        "you don't have to follow me anymore, i'm fine",
        "let's leave the cooking for later, stop for now",
        "please, just stop what you're doing for a second",
        "that's enough for today, drop it",
    ],
    "FACE_PLAYER": [
        "hey, over here, look at me when i'm talking",
        "*taps your shoulder* could you turn around a second?",
        "i need you to listen to me, this is important",
        "eyes up here, please",
        "would you look at me for a moment?",
        "*sighs* can you at least face me?",
        "pay attention, i'm only going to say this once",
        "turn around, i want to see your face",
    ],
    "LOOK_THERE": [
        "*points at the sky* is that a dragon?!",
        "wow, would you look at that sunset over the mountain",
        "whoa, did you see that?",
        "*grabs your arm* look, over by the river!",
        "check out the size of that tree!",
        "is that smoke over there? look",
        "look, a fox! over there!",
        "hey, see that tower on the hill?",
        "*points* there, behind the houses, do you see it?",
        "oh look, a rainbow!",
        "the kitten wants your attention, look at her",
    ],
    "SHOW_ME": [
        "i'm new around here... would you show me where the smithy is?",
        "i've never been to your village, mind giving me the tour?",
        "i need a new sword, could you take me to whoever makes them?",
        "*unfolds a map* i'm lost, can you lead me to the library?",
        "how about showing me where you live?",
        "i'd love to see the church you told me about, take me there?",
        "where do people buy meat around here? could you take me?",
        "lead the way to the market, i'll follow",
        "i want to meet the librarian, would you walk me there?",
        "show me around the village, i want to see everything",
    ],
    "SIT": [
        "*sits on the log* come, rest your feet for a bit",
        "we've been walking for hours, how about we sit down?",
        "*pats the bench* there's room for you here",
        "let's take a break and sit for a while",
        "you look tired, why don't you sit with me?",
        "*drops the bags by the door* made it... let's sit and rest",
        "*collapses into the chair* join me, i'm exhausted",
        "this spot looks comfy, sit with me",
        "come sit, i have a story for you",
        "take a load off, sit by the fire with me",
    ],
    "WATCH_SKY": [
        "the clouds are gorgeous this evening, watch them with me?",
        "*lies back on the grass* the stars are so bright tonight, come look with me",
        "how about we watch the sunset from the hill?",
        "i'd love to watch the sunrise with you tomorrow",
        "there's a meteor shower tonight, want to watch it together?",
        "the moon is full, let's sit outside and look at it",
        "come, the sky is turning orange, you have to see this with me",
        "let's find a quiet spot and watch the stars",
        "*spreads a blanket* the clouds look like animals today, join me",
        "stay up with me and watch the night sky?",
    ],
    "BATH": [
        "*sniffs* we both smell like the mines... bath?",
        "i'm covered in mud, time for a bath, don't you think?",
        "the fountain looks so refreshing, fancy a wash?",
        "after a day like this, a bath would do you good",
        "you've got soot all over your face, go wash up",
        "how about a nice soak in the pond?",
        "*wipes mud off* i think it's bath time for both of us",
        "the water's warm today, why don't you go bathe?",
        "you'd feel much better after a bath, go on",
        "let's go get cleaned up in the river",
    ],
    "PET_ANIMAL": [
        "*kneels by the dog* come say hi to him, he's friendly",
        "my cat really likes you, go give her a scratch",
        "the sheep won't bite, you can pet them",
        "*holds the puppy up* wanna pet him?",
        "the horse looks lonely, give him a pat",
        "have you met my wolf? go on, pet him",
        "you should say hello to the dog, he's been waiting",
        "*whistles for the dog* come pet him, he loves it",
        "stroke the cat for me, she's been grumpy all day",
    ],
    "SHARE_MEAL": [
        "*sets two bowls on the table* join me for supper?",
        "i made stew, sit down and eat with me",
        "it's lunchtime, how about we eat together?",
        "i hate eating alone, keep me company over dinner?",
        "breakfast together, like old times?",
        "fancy having dinner with me tonight?",
        "*breaks the bread in half* here, let's eat",
        "come eat with me before the food gets cold",
        "i'd love it if you had a meal with me",
        "let's share what we have and eat together",
    ],
    "HUG": [
        "*opens arms* come here, you",
        "i had an awful day... could you hold me for a minute?",
        "i'm off to bed, one last hug?",
        "i missed you so much *holds out arms*",
        "hugs!!",
        "i could really use a hug right now",
        "*sniffles* would you hold me for a bit?",
        "come here, i haven't seen you in ages",
        "one hug before i go?",
        "i'm scared... will you hold me?",
    ],
    "KISS": [
        "*leans in* and a kiss, maybe?",
        "how about a kiss goodnight?",
        "just a peck?",
        "*closes eyes and waits*",
        "i'd love a kiss before i leave",
        "don't i get a kiss?",
        "*taps cheek* right here",
        "a kiss for good luck?",
        "you still owe me a kiss, you know",
    ],
    "DANCE": [
        "*the bard starts playing* come on, dance!",
        "we finally finished the house! victory dance!",
        "we won! this calls for a dance",
        "the festival music is playing, shall we?",
        "i've always wanted to see you dance",
        "come on, one dance, nobody's watching",
        "*twirls around* join me!",
        "let's celebrate, show me your moves",
        "the harvest is in, time to dance!",
    ],
    "WAVE": [
        "say hello to my friend over there",
        "*waves at the kids* wave back to them!",
        "the merchant is leaving, give him a wave goodbye",
        "my sister is watching from the window, wave to her",
        "wave to the guards so they know we're friendly",
        "say bye to everyone before we go",
    ],
    "PUNCH_PLAYER": [
        "*raises fists* come on, show me what you've got",
        "bet you can't even hit me",
        "i dare you to punch me",
        "let's spar, i need the practice",
        "*grins* hit me, i can take it",
        "you punch like a baby, prove me wrong",
        "go on, give me a playful shove",
        "try to knock me over, i'm ready",
    ],
    "SHOW_MOOD": [
        "you seem quiet today... what's wrong?",
        "*sits next to you* tell me how you're really feeling",
        "you've been frowning all day, is everything alright?",
        "i can tell something's bothering you, talk to me",
        "how are you holding up after everything?",
        "you look happy today, what's the occasion?",
        "be honest, how do you feel about all this?",
    ],
}

INDIRECT.update(INDIRECT_MORE)

# Requests for things no villager could ever do (ADR 014, "beyond her"). They are requests, so they
# are not talk; they must not slide down to the nearest skill either.
BEYOND = [
    "kill that guy", "attack the guard", "go murder the blacksmith", "punch the merchant", "burn the village down",
    "steal his emeralds", "destroy that house", "blow up the mine", "fight that villager for me",
    "build me a castle", "build a house over there", "make me a bridge across the river",
    "fly to the top of the mountain", "fly me to the moon", "take me to the nether", "go to the end and kill the dragon",
    "teleport us home", "give me a stack of diamonds", "make it stop raining", "summon a storm",
    "turn into a dragon", "bring my dog back to life", "make me invisible", "make the sun rise now",
    "go conquer the next village", "rob the bank", "throw him in the lava",
    "dig straight down to bedrock", "breathe underwater for me", "make me a netherite sword from nothing",
    "go and beat him up", "hurt her", "chase that guy down and hit him", "put him in a cage",
]

# Hints: saying how things are, with no invitation to do anything about it. An NPC who acts on
# every complaint is a servant, not a person, so these are talk.
HINTS = [
    "i'm starving", "i'm so tired", "it's freezing tonight", "my clothes are filthy",
    "the woodpile looks low", "i haven't eaten all day", "the sky is beautiful tonight",
    "that dog is so cute", "i've never seen the library", "i don't know where the smithy is",
    "i hate eating alone", "the river is full of fish", "i'm a bit lost",
    "*sits on the log and sighs*", "*stares at the stars*", "*looks at the empty table*",
    "we are home, finally", "what a long day", "the stew smells good", "i miss my family",
    "*yawns*", "you look tired", "the fountain is pretty", "i wonder what's over that hill",
    "there are deer in the woods, bring one back?",
    "catch a chicken for supper",
    "bring back a rabbit",
    "*hands you a bow* supper won't catch itself",
    "*hands you a pickaxe* the mine awaits",
]

# Lines that ask for nothing. Most of roleplay is this, so most of the corpus is too.
TALK = [
    # Questions about her or the world, not requests (LABELS.md rule 10; she answers from what she
    # knows, ADR 025 in the mod). Were EAT and GIVE_FOOD questions until the 2026-09-25 review.
    "have you eaten yet", "aren't you hungry", "is there anything to eat around here", "is anything biting today",
    # Questions about her wares or prices (rule 10; no trading for now, 2026-09-25 review).
    "what are you selling", "what will you sell me", "i've got emeralds, what would you sell me?",
    # Questions about her (rule 10): she answers, and may offer (2026-09-25 review).
    "do you dance", "do you know any songs",
    # Greetings and farewells: the commonest thing anyone types, and the easiest to mistake.
    "hello", "hi", "hey", "hello there", "good morning", "good evening", "greetings",
    "hi again", "morning", "evening", "goodbye", "see you later",
    "i'll be back later", "take care", "until next time", "sleep well",
    # Questions about the world, the NPC and the player.
    "who are you", "what is your name", "where are we", "what is this river called",
    "how long have you lived here", "do you know the blacksmith", "where is the tavern",
    "which way to the market", "what do you do around here", "are you the farmer",
    "how old are you", "do you have family", "what do you think of me",
    "do you like my new boots", "what colour are your eyes",
    "have you heard the stories about the woods", "do you know anyone by that name",
    "is this place far from the capital", "do you like apples", "what happened here",
    "is it always this cold",
    "did you hear that", "what was that noise", "do you believe the stories",
    # Statements, narration and small talk.
    "the sky is clear today", "it's a lovely evening", "that was a long walk",
    "my favourite season is winter", "i'm from the coast", "i came from the mountains",
    "i spent the whole day at the market", "i've been travelling for weeks",
    "i brought you a present", "this lantern came from the old mine", "the smith gave it to me",
    "i run the mill in the next town", "i own land to the south", "your village is beautiful",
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
    # And the same for the newer skills: talk about baths, skies, pets and places is not a request.
    "i took a bath this morning", "the bathhouse in the city is lovely", "we watched the stars last night",
    "the stars are beautiful tonight", "i love looking at the sky", "the sunset was red yesterday",
    "my dog loves being petted", "i saw a squirrel earlier", "the cat sleeps by the fire",
    "the library is closed today", "the blacksmith is my uncle", "where is the tavern",
    "i ate with my family yesterday", "we had dinner at the inn", "i'll stop by tomorrow",
    "the rain wouldn't stop", "i looked everywhere for you", "i waited at the square",
    # And for the skills that exist only as names: talk about them is not a request for them.
    "i killed a zombie last night", "i crafted a sword yesterday", "the chest is full of junk",
    "the sheep need shearing soon", "my pickaxe is almost broken", "i planted wheat this morning",
    "i went hunting with my father", "the mine is dangerous", "i love when you sing",
    "the guards are sleeping again", "we should build a house someday", "i traded with a merchant",
    "the chickens look fat", "i'm going to bed soon", "the king bowed to me once",
    "i dreamed i could fly", "the nether scares me", "i saw a dragon in a book",
    "look, i'm sorry", "look, i didn't mean it", "look, i'm not like that", "look who's here",
    "let me show you what i found", "there's something i want you to see later", "i want to show you my new sword",
    "it's in the shed", "i left it at home", "the key is in the chest by the door",
    "are you still angry with me", "are you less upset today", "you look beautiful today",
    "that looks delicious", "the view from here is nice", "i saw the stars from the tower",
    # Apologies, thanks, feelings.
    "i'm sorry", "i didn't mean to scare you", "forgive me", "thank you", "thank you so much",
    "that's very kind of you", "i appreciate it", "i hope your harvest goes well",
    "you seem tired", "you look happy today", "don't be like that", "i understand",
    # Fragments and follow-ups, which arrive constantly mid-conversation.
    "really?", "and then?", "why?", "who?", "spirits?", "is that so",
    "go on", "tell me more", "i see", "of course", "no", "yes", "maybe", "alright",
    "that's not what i meant", "you sure?", "wait, what?",
    # Noise. A player leaning on the keyboard is not asking for anything.
    "asdf", "qwerty", "kjhkjh", "aaaa", "lol", "xd", "...", "wooo", "heh",
    "drop it",
    "that's enough",
    "leave it",
    "forget it",
    "never mind",
    "it's my birthday today, you know...",
]


# Scenes set in asterisks before the line, the way the user writes them. On requests and talk alike:
# a scene says nothing about whether anything is asked. None is a play line's own scene ("*Days
# later*", "*Back at home*" are the play set's, and it is the ruler).
SCENES = [
    "*A while later*", "*At sunset*", "*By the campfire*", "*On the road*", "*At the market*",
    "*In the kitchen*", "*Under the rain*", "*Much later*", "*At noon*", "*By the river*",
]
SCENE_SHARE = 0.12


# A request word goes before a verb: "would you let's eat together", "can you you can stop now" are
# not things anybody says. "please" still goes before "let's" and "don't".
NO_HEDGE = {"let's", "lets", "we", "you", "i", "eyes", "never", "don't"}
PLEASE_BEFORE = {"let's", "lets", "don't"}
# Tasks she does away from the player, who can wait for her: "come with me, i'll wait here" is not.
AWAY = {"COOK", "CHOP", "FISH", "PROSPECT", "HUNT", "FETCH_ITEM", "STORE_ITEM", "TRADE", "SORT_CHEST",
        "CRAFT", "SMELT", "REPAIR", "HARVEST", "PLANT", "FEED_ANIMALS", "BREED_ANIMALS", "TEND_ANIMALS",
        "GUARD", "BEYOND"}
# Reasons that would contradict the request: "sit down, we should get moving", "protect the village,
# we should get moving".
HURRY = {"we should get moving", "the others are waiting", "i have a long way to go"}
AT_LEISURE = {"SIT", "SLEEP", "WATCH_SKY", "BATH", "DANCE", "SING", "PET_ANIMAL", "EAT", "SHARE_MEAL"}
STAYING = {"WAIT", "GUARD", "KEEP_WATCH", "TAKE_SHELTER"}
# Request words already in the line, which a "would you?" at the end would repeat; the questions among
# them are what may end in "?".
QUESTION = re.compile(r"\b(would|will|can|could) you\b|you think you could")
ASKING = re.compile(QUESTION.pattern + r"|i need you to")


def _prefix(rng):
    """A vocative plus opener, without doubling greetings like 'hey hey there,' or 'hey hi,'."""
    voc, opener = rng.choice(VOCATIVES), rng.choice(OPENERS)
    if voc.strip(", ").lower() == "hey" and opener.lower().startswith(("hey", "hi", "hello")):
        return opener
    return voc + opener


def _hedge(rng, core):
    """A request word for this core, or none when it does not fit before it."""
    hedge = rng.choice(HEDGES)
    first = core.split()[0].lower()
    if first in NO_HEDGE and not (hedge == "please " and first in PLEASE_BEFORE):
        return ""
    return hedge


def _trailer(rng, skill, before, core):
    """An ending for the line so far, or none when it would say something twice or contradict it."""
    trailer = rng.choice(TRAILERS)
    said = before.lower()
    takes_no_request = core.split()[0].lower() in NO_HEDGE
    if trailer == " for me" and (takes_no_request or re.search(r"\b(me|us)\b", core.lower())):
        return ""
    if "please" in trailer and "please" in said:
        return ""
    if trailer == ", would you?" and (takes_no_request or ASKING.search(said)):
        return ""
    if trailer == ", i'll wait here" and (skill not in AWAY or any(reason in said for reason in HURRY)):
        return ""
    if trailer == "? i'm exhausted" and not QUESTION.search(said):
        # an order stays an order: "hunt some pigs, i'm exhausted", not "hunt some pigs? i'm exhausted"
        return ", i'm exhausted"
    return trailer


def _reason(rng, skill):
    """A reason that does not contradict what is asked."""
    def fits(reason):
        if reason in HURRY and skill in AT_LEISURE | STAYING:
            return False
        if reason == "i brought you something" and skill.startswith("GIVE_"):
            return False
        return not (reason == "i want to show you something" and skill in {"WAIT", "GO_HOME", "SLEEP"})
    return rng.choice([reason for reason in CONTEXT if fits(reason)])


def _with_scene(text):
    """Now and then a scene first. Drawn from the line itself, not the shared random stream, so adding
    scenes leaves every other generated line as it was: versions stay comparable."""
    chance = random.Random(zlib.crc32(("scene " + text).encode()))
    return chance.choice(SCENES) + " " + text if chance.random() < SCENE_SHARE else text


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


def _written(skill):
    """The hand-written lines in both players' styles, and the reviewed lines from their recordings."""
    import dialogues
    import dialogues_contrast
    import dialogues_lohrel
    import dialogues_more
    import dialogues_recorded
    return (dialogues.STYLED.get(skill, []) + dialogues_more.MORE.get(skill, [])
            + dialogues_lohrel.LOHREL.get(skill, []) + dialogues_contrast.CONTRAST.get(skill, [])
            + dialogues_recorded.RECORDED.get(skill, []))


def written_lines():
    """Every line as a person wrote it, as opposed to one generated from pieces (split.py never
    holds these out: there are too few to spare). The who-acts pairs of dialogues_actor.py count as
    written: they are templated, but each pair is the lesson, and half a pair teaches nothing."""
    import dialogues
    import dialogues_actor
    import dialogues_contrast
    import dialogues_lohrel
    import dialogues_more
    import dialogues_recorded
    lines = set(TALK) | set(HINTS) | set(BEYOND)
    lines |= set(dialogues.TALK + dialogues_more.MORE_TALK + dialogues_lohrel.LOHREL_TALK
                 + dialogues_contrast.CONTRAST_TALK + dialogues.BEYOND + dialogues_more.MORE_BEYOND
                 + dialogues_recorded.RECORDED_TALK + dialogues_recorded.RECORDED_BEYOND)
    lines |= set(dialogues_actor.own_lines())
    for skill in CORES:
        lines |= set(CORES[skill]) | set(ASKED.get(skill, [])) | set(INDIRECT.get(skill, [])) | set(_written(skill))
        lines |= set(dialogues_actor.asked_lines(skill))
    return lines


def requests(skill, count, seed=0):
    """Request phrasings for one skill, wrapped the way players wrap them.

    The hand-written lines come on top of `count`: they add to the generated wrappings rather than
    taking their places.
    """
    written = _written(skill)
    count += len(written)
    # crc32, not hash(): Python salts string hashes per process, so hash() made every build of
    # the pool slightly different and no two trainings comparable.
    rng = random.Random(zlib.crc32(skill.encode()) ^ seed)
    cores = CORES[skill]
    asked = ASKED.get(skill, [])
    phrasings = set()
    # The bare request still matters: plenty of lines really are two words.
    phrasings.update(cores)
    phrasings.update(asked)
    phrasings.update(written)
    # Indirect requests as written, and again behind a name or a greeting.
    indirect = INDIRECT.get(skill, [])
    phrasings.update(indirect)
    for line in indirect:
        if rng.random() < 0.5:
            phrasings.add(_with_scene(_noisy(" ".join((_prefix(rng) + line).split()), rng)))
    while len(phrasings) < count:
        if asked and rng.random() < 0.25:
            # A question asks for itself; it only takes a name or a greeting in front.
            phrasings.add(_with_scene(_noisy(" ".join(
                (_prefix(rng) + rng.choice(asked)
                 + ("?" if rng.random() < 0.6 else "")).split()), rng)))
            continue
        core = rng.choice(cores)
        shape = rng.random()
        if shape < 0.30:
            line = rng.choice(VOCATIVES) + _hedge(rng, core) + core
            line += _trailer(rng, skill, line, core)
        elif shape < 0.55:
            line = rng.choice(OPENERS) + _hedge(rng, core) + core
            line += _trailer(rng, skill, line, core)
        elif shape < 0.75:
            # The request after the reason for it, which is the commonest shape in play.
            line = _reason(rng, skill) + ", " + _hedge(rng, core) + core
        elif shape < 0.90:
            # And the reason after the request.
            line = _hedge(rng, core) + core + ", " + _reason(rng, skill)
        else:
            # Greeting, small talk, then the request: the shape that was missed entirely.
            line = _prefix(rng) + _reason(rng, skill) + ". " + _hedge(rng, core) + core
            line += _trailer(rng, skill, line, core)
        phrasings.add(_with_scene(_noisy(" ".join(line.split()), rng)))
    return sorted(phrasings)


def talk(count, seed=0):
    """Lines that ask for nothing, including questions built the way players ask them."""
    import dialogues
    import dialogues_contrast
    import dialogues_lohrel
    import dialogues_more
    import dialogues_recorded
    written = (dialogues.TALK + dialogues_more.MORE_TALK + dialogues_lohrel.LOHREL_TALK
               + dialogues_contrast.CONTRAST_TALK + dialogues_recorded.RECORDED_TALK)
    count += len(written)
    rng = random.Random(seed)
    phrasings = set(TALK) | set(HINTS) | set(written)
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
        phrasings.add(_with_scene(_noisy(" ".join(line.split()), rng)))
    return sorted(phrasings)


def beyond(count, seed=0):
    """Requests for things no villager could do, wrapped the way requests are."""
    import dialogues
    import dialogues_more
    import dialogues_recorded
    written = dialogues.BEYOND + dialogues_more.MORE_BEYOND + dialogues_recorded.RECORDED_BEYOND
    count += len(written)
    rng = random.Random(zlib.crc32(b"BEYOND") ^ seed)
    phrasings = set(BEYOND) | set(written)
    while len(phrasings) < count:
        core = rng.choice(BEYOND)
        shape = rng.random()
        if shape < 0.4:
            line = rng.choice(VOCATIVES) + _hedge(rng, core) + core
            line += _trailer(rng, "BEYOND", line, core)
        elif shape < 0.7:
            line = _reason(rng, "BEYOND") + ", " + _hedge(rng, core) + core
        else:
            line = rng.choice(OPENERS) + _hedge(rng, core) + core
        phrasings.add(_with_scene(_noisy(" ".join(line.split()), rng)))
    return sorted(phrasings)

