# The prompts: what the models read as options

Every stage of the cascade chooses by reading these descriptions, so each must say plainly who does
what, and no two options at the same stage may both fit an ordinary line. This is the audit of
2026-09-25, of the wording planned for v15 (branch `wording-v15`, ADR 023 in the mod) against the
shipped v14 wording. Nothing here is trained yet: changes are proposed for approval.

## Token budget

Each stage packs its question and options into a fixed head: every option is cut at 48 tokens, and if
all of them overrun the head, every one is cut to an equal share. Measured with mmBERT's tokenizer:

| stage | head | shipped | planned | margin (planned) |
| --- | --- | --- | --- | --- |
| gate, 5 options | 176 | 134 | 153 | 23 (the question needs ~10; room for ~7 more) |
| router, 14 options | 272 | 208 | 224 | 48 |
| skills, one group + nothing (worst: GOING) | 220 | 74 | 78 | 142 |
| skills, two groups + nothing (worst: FOOD+GOING) | 220 | 120 | 125 | 95 |

Nothing is cut today. The gate is the tight one: any wording added there must stay within about 7
tokens.

## Stage 1, the gate

| option | planned wording | finding |
| --- | --- | --- |
| WORK | the player asks her to do work: food and eating, gathering, fetching or putting away items, crafting, farming and animals | Fine. |
| COMPANY | the player asks her to come along, go somewhere, stay, stop, rest, look at something, or keep them safe | **Bathing is missing** (the RESTING group bathes; "rest" does not say bath). **G1** |
| AFFECTION | the player asks her for affection or play, or gives it for her to return: a hug, a kiss, a dance, a song, a greeting, a playful shove, petting an animal, or a gift from her | **"a greeting" collides with TALKING's greetings**: "hello Nadia" fits both. WAVE is a wave, not every hello. Holding hands is missing (TOUCH has it). **G2** |
| TALKING | nothing is asked of her: the player is talking, asking questions, or telling what they themselves are doing or will do | **"asking questions" also fits every request put as a question** ("can you chop wood?"). The shipped "asking about the world" was narrower. Hints ("I'm starving", NONE by our rule) are not named. **G3** |
| BEYOND | the player asks her for something no villager could do: attack or kill someone, build, fly, travel to other worlds, or make things appear | **"attack or kill someone" collides with DEFEND_ME**, which fights off what attacks the player ("kill that zombie!"). What is beyond her is harming a person or a villager. **G4** |

## Stage 2, the router

| group | planned wording | skills | finding |
| --- | --- | --- | --- |
| FOOD | food: cooking, handing the player food, or her eating, alone or with the player | COOK, GIVE_FOOD, EAT | Fine. |
| GATHERING | gathering: wood, fish, ore, crops, hunting | CHOP, FISH, PROSPECT, HARVEST, HUNT | **Crops sit here and in FARM** ("planting"). "Harvest the wheat" fits both groups. **R1** |
| ITEMS | items: fetching something from a chest, putting things away, giving, trading, sorting | FETCH_ITEM, STORE_ITEM, GIVE_ITEM, TRADE, SORT_CHEST | **"giving" collides with FOOD (handing food) and GIFTS.** GIVE_ITEM is her handing over something she carries. **R2** |
| CRAFTING | crafting: making, smelting or repairing an item | CRAFT, SMELT, REPAIR | Fine. |
| FARM | farm and animals: planting, feeding, breeding, shearing or milking | PLANT, FEED_ANIMALS, BREED_ANIMALS, TEND_ANIMALS | See R1: harvesting belongs here, beside planting. |
| GOING | going places: follow, wait, stop, lead the way, go home | FOLLOW, WAIT, STOP, SHOW_ME, GO_HOME | **"go home" invites "let's head back home, follow me"**, the line play got wrong: GO_HOME is her going home on her own. "stop" is stopping anything she does, not only walking. **R3** |
| ATTENTION | attention: look at the player, or at something they point out | FACE_PLAYER, LOOK_THERE | Fine. |
| RESTING | resting: sit, sleep, bathe, watch the sky | SIT, WATCH_SKY, BATH, SLEEP | Fine. |
| PROTECTION | protection: guard a place, defend the player, keep watch, take shelter | GUARD, DEFEND_ME, KEEP_WATCH, TAKE_SHELTER | Fine (see G4). |
| TOUCH | touch: a hug, a kiss, holding hands, petting an animal | HUG, KISS, HOLD_HANDS, PET_ANIMAL | Fine. |
| PLAY | play: dance, sing, wave, bow, a playful shove | DANCE, SING, WAVE, BOW, PUNCH_PLAYER | Fine. |
| GIFTS | gifts: she gives the player a gift | GIVE_GIFT | Fine. |
| TALKING, BEYOND | as at the gate | | As G3, G4. |

## Stage 3, the skills

Fine as planned: COOK, EAT, CHOP, FISH, PROSPECT, HUNT, FETCH_ITEM, STORE_ITEM, TRADE, SORT_CHEST,
CRAFT, SMELT, REPAIR, PLANT, FEED_ANIMALS, BREED_ANIMALS, TEND_ANIMALS, FOLLOW, WAIT, SHOW_ME,
FACE_PLAYER, LOOK_THERE, SIT, WATCH_SKY, BATH, SLEEP, GUARD, DEFEND_ME, KEEP_WATCH, TAKE_SHELTER, HUG,
KISS, PET_ANIMAL, DANCE, SING, BOW, PUNCH_PLAYER, GIVE_GIFT.

| skill | planned wording | finding |
| --- | --- | --- |
| GIVE_FOOD | give the player food for the player to eat, fetching it from a nearby chest if they carry none | "if **they** carry none": the player, which is right, but "they" reads either way. **S1** |
| HARVEST | farm: harvest crops, wheat, or replant a field | **"replant a field" is PLANT's job**, and "farm:" is a leftover prefix. **S2** |
| GIVE_ITEM | give the player something they are carrying | **Says the player carries it** ("they"): the reverse of the skill, which is her handing over what she carries. **S3** |
| STOP | stop whatever you are doing right now | The only option in the second person ("you"); the others are plain actions. **S4** |
| GO_HOME | go back home | See R3: say she goes on her own. **S5** |
| WAVE | wave or greet the player | "greet" collides with NONE's greetings (G2). **S6** |
| HOLD_HANDS | hold the player's hand | HUG and KISS now include returning one; holding hands should too ("*takes her hand*"). **S7** |
| NONE | nothing is asked of her: greetings, small talk, questions, or the player telling what they themselves are doing or will do | "questions" as in G3; hints not named. **S8** |

Pronouns: the options are plain actions ("cut down trees"). When the mod tells the dialogue model
what she agreed to, it swaps "herself" for "yourself" (DecisionDirection); any "she" or "her" added
to an option needs the same swap, or she is told "you agreed to give the player something she is
carrying".

## Proposed wording

For approval. The gate's wording is written to its budget: a first draft that simply added the fixes
came to 172 of 176 tokens, which would have cut every gate option to 32 tokens, and AFFECTION alone hit
the 48-token cap. This version is 149 (the planned one is 153), every option under 48.

| where | proposed |
| --- | --- |
| WORK | the player asks her to work: food and eating, gathering, fetching or storing items, crafting, farming, animals |
| COMPANY | the player asks her to come along, go somewhere, stay, stop, rest, bathe, look at something, or keep them safe |
| AFFECTION | the player asks her for affection or play, or gives it to return: hugs, kisses, holding hands, dancing, singing, waving, a playful shove, petting animals, her gifts |
| TALKING | nothing is asked of her: chatting, greetings, questions about her or the world, hints, or the player telling what they themselves do or will do |
| BEYOND | the player asks her for what no villager could do: hurt a person, build, fly, travel to other worlds, make things appear |
| GATHERING | gathering: wood, fish, ore, hunting |
| FARM (+HARVEST) | crops and animals: harvesting, planting, feeding, breeding, shearing or milking |
| ITEMS | items: fetching something from a chest, putting things away, handing over something she carries, trading, sorting |
| GOING | going places: follow, wait, stop what she is doing, lead the way, go home on her own |
| GIVE_FOOD | give the player food for the player to eat, fetched from a nearby chest if the player carries none |
| HARVEST | harvest ripe crops, such as wheat or carrots |
| GIVE_ITEM | give the player something from her own pack |
| STOP | stop whatever is being done right now |
| GO_HOME | go back home on her own |
| WAVE | wave at the player |
| HOLD_HANDS | hold the player's hand, or take the hand they offer |
| NONE | nothing is asked of her: greetings, small talk, questions about her or the world, hints, or the player telling what they themselves are doing or will do |

Moving HARVEST from GATHERING to FARM changes a group in the mod (SkillGroup) as well as here.

## Open questions (labelling rules, step 2)

- **A hint about her** ("aren't you hungry?", "you look tired") is labelled EAT or SLEEP in places, while
  a hint about the player ("I'm starving") is NONE. One rule for both?
- **A suggestion** ("you should eat", "you should rest"): a request, as the planned data treats it?
- **Killing monsters** ("kill that zombie!"): DEFEND_ME, not BEYOND (G4)?
