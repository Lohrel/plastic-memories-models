# Line-by-line review of the training data

Step 3 of the plan (DATA.md): every English line of each skill family read against LABELS.md, before
v15 is trained. Per family: what was read, what is wrong, and what was decided. Fixes that belong to
the generator (roleplay.py) are collected at the end, for step 4.

## FOOD: COOK, GIVE_FOOD, EAT (2026-09-25)

Read: 749 lines. COOK 195 (98 written, 97 generated), GIVE_FOOD 180 (84, 96), EAT 374 (170, 204).

### Labels that break the rules

| lines | now | should be | rule |
| --- | --- | --- | --- |
| "have you eaten yet?", "aren't you hungry?" and 17 wrappings of them (roleplay.ASKED["EAT"]) | EAT | NONE | 10, and the settled example in LABELS.md |
| "*collapses on the bench* I'd kill for an apple right now." | GIVE_FOOD | NONE | 9 (a hint) |
| "Sora, I need food before we go to the mines" | GIVE_FOOD | NONE | 9 |
| "Hana, the guests arrive at sundown and nothing's on the fire yet..." | COOK | NONE | 9 |
| "*rubs hands together* Lena, it's freezing, a hot meal would be perfect right now." | COOK | NONE | 9 |

### Arguable, settled

- "is there anything to eat around here?" (4 lines, GIVE_FOOD): a question about the world, NONE.
  She answers from what her kitchen holds (ADR 025 in the mod). "do you have any food?" asks her to
  hand some over and stays GIVE_FOOD.
- "*hands over the meat* your cooking is so much better than mine" (COOK): the meat handed over is
  the ask, as "*holds up a raw porkchop* ...help?". Stays COOK.

### Applied

- The questions and hints above moved to talk (NONE), each with a comment saying why.
- EAT made with a third of the usual generated wrappings for each of its two sources: 208 lines
  (COOK 190, GIVE_FOOD 175), every hand-written one kept.
- The 160 Portuguese lines (every family, not only FOOD) moved to `dialogues_pt.py` and added to the
  pool as Portuguese, untranslated. Found with a Portuguese word list and read one by one.
- None of the moved lines is close to a play-set line (all under 0.62).

### Settled with the user

- "but im hungry now" stays COOK in the play set: it was a request, answering something she said.
  The models do not see her previous line, so read alone it looks like a hint (rule 9) and is
  likely to stay a miss; that is the line's context, not a labelling error.

### Found in this family, wider than it

- **Portuguese lines in the English pool** (160 across the catalogue, 12 here: "cozinha a carne pra
  mim?", "tem comida ai?", "vamo comer junto?"). They were sent to NLLB as English and came back as
  noise in seven languages. Moved (see Applied).
- **Food from a chest is GIVE_FOOD** ("get me the golden carrot from the chest"): the rule to write
  down, and to check in ITEMS (FETCH_ITEM must not hold food asked for to eat).
- **EAT had twice the lines** (374): generated wrappings were made for EAT and for the folded
  SHARE_MEAL at full count each. Evened (see Applied).

### Fine

The rest reads right: requests in every form (orders, questions, wishes, "you know the drill"),
together is the skill (rule 2), suggestions are requests (rule 3, "you should eat"), GIVE_FOOD's
food is for the player and EAT's for her, and "*hands her a plate* this one's yours, eat up" is EAT.

## GATHERING: CHOP, FISH, PROSPECT, HUNT (2026-09-25)

Read: 769 lines. CHOP 199 (96 written), FISH 190 (88), PROSPECT 190 (82), HUNT 190 (80).

### Decided with the user

- **Chopping, mining and hunting start only when asked in so many words** (LABELS.md rule 7): they
  can be dangerous, so no reading between the lines. What else asks for a material is FETCH_ITEM (she
  looks in storage), for food GIVE_FOOD (she looks in the kitchen); pointing at game or a tree asks
  nothing. When storage has none, the player asks her to chop or mine.
- **No trading for now.** "quanto custa isso" (how much is this?) is nothing asked.
- **"me ajuda" (help me)** is nothing asked: any help, not a fight.

### Applied

- 65 lines relabelled, each by hand: 40 to FETCH_ITEM ("get me some logs", "wood pls", "go get wood
  from the forest", "get redstone", "pega umas madeiras ai"), 6 to GIVE_FOOD ("bring back meat", "go
  get pork", "get me some mutton from the sheep"), 19 to nothing asked (the three hints; "the forest
  is full of game"; "*hands over the axe* The forest is right there"; "there are deer in the woods,
  bring one back?"; "go get a cow for dinner", an animal with no hunting said). Generator cores moved
  with them, so their wrappings follow.
- **A bug in the first move, caught by the independent review:** ten lines were added to roleplay.py
  as repeated `"FETCH_ITEM":` keys in dicts that already had one; Python keeps only the last, and a
  later `.update()` replaced it, so the ten were silently dropped. My check had compared the source
  text, not what the code builds. Fixed: the ten are in the existing lists, every data file is
  scanned for duplicate keys (none), and all 65 lines were looked up in the built catalogue under
  their planned labels.
- CHOP had 3 direct cores left, HUNT 4: direct ones added ("fell that tree", "cut some logs for me",
  "chop down the oak by the house", "hunt some rabbits", "kill a pig for meat"), none close to a play
  line. Every CHOP, PROSPECT and HUNT line, English and Portuguese, now says chop/cut/fell,
  mine/dig or hunt/kill.
- The who-acts activity "gather some logs" (CHOP) is now "cut some logs".
- "is anything biting today" is a question (rule 10): talk, no longer FISH. "see if anything is
  biting" asks her to try, and stays FISH.
- The play set follows the rule: "now I need some wood, can you get it for me?" (Zeh) is FETCH_ITEM,
  was CHOP; "here I found a tree" (Zeh) is nothing asked and scored, was an arguable CHOP.

Sizes now (English): CHOP 181, PROSPECT 182, HUNT 179, FISH 190, FETCH_ITEM 198, GIVE_FOOD 180.

### The wording follows the rule (approved)

CHOP read "cut down trees, gather wood or logs" and GATHERING "gathering: wood, fish, ore, hunting":
both invited "get me some wood". Now CHOP "cut down trees for their wood", GATHERING "chopping trees,
fishing, mining, hunting". Measuring this found the router's approved wording over its token budget
(PROMPTS.md, correction); the router wording was shortened with the user's approval, and
`test_budget.py` now fails on any overflow.

TRADE stays a recognised skill that is not built: asked to trade, she says she cannot for now.

Left for the ITEMS review: FETCH_ITEM reads "from a chest or storage" and GIVE_FOOD "fetched from a
nearby chest", while their lines now include "go get wood from the forest" and "get us meat from the
forest"; the wording should say what she does (looks in storage, in the kitchen) without narrowing
what the player may say.

Left for the PLAY review: WAVE and BOW are still skills of PLAY in the data, while PLAY's wording no
longer names them (they come from her reply, ADR 024); their lines are relabelled there.

### Fine

The rest reads right: requests in every form, together is the skill, suggestions are requests, and
the players' own terse lines ("yo axe time", "dig dig", "hunting time").

## ITEMS: FETCH_ITEM, STORE_ITEM, GIVE_ITEM, TRADE, SORT_CHEST (2026-09-25)

Read: 940 lines. FETCH_ITEM 198 (103 written), STORE_ITEM 190 (79), GIVE_ITEM 172 (59), TRADE 190
(81), SORT_CHEST 190 (77).

### Applied

- Food asked for is GIVE_FOOD (rule 7), three lines were FETCH_ITEM: "love, go get the bread from the
  kitchen chest?", "Would you fetch the cake mix from the pantry chest?", "Hana, would you bring the
  golden apple from the vault?".
- A bare need is a hint (rule 9, as decided for GATHERING): "I need the map, it's in the chest at
  home." is nothing asked. "*points at the house* My book is in the chest by the bed." points, and
  stays FETCH_ITEM.
- Questions about her wares or prices are nothing asked (rule 10), as "quanto custa isso" already
  was: "how much for the saddle", "what are you selling" (and its generated wrappings), "what u
  selling", "Sora, do you trade in books?", "i've got emeralds, what do you sell?", eleven lines in
  all. Offers and asks stay TRADE ("sell me some bread", "let's trade"); TRADE stays recognised and
  unbuilt.
- Moved with the mover now refusing to add a label a dict lacks (the duplicate-key bug), and checked
  in the built catalogue: every line under its planned label, no duplicate keys.

### Fine

STORE_ITEM and SORT_CHEST read right throughout, terse lines included ("tidy", "stash this", "Our
storage needs sorting, Jonah."). GIVE_ITEM asks for what she carries or holds.

### Decided with the user

- **Wording (approved).** FETCH_ITEM read "bring the player a particular item from a chest or storage" and
  GIVE_FOOD "give the player food for the player to eat, fetched from a nearby chest if the player
  carries none", while their lines include "go get wood from the forest" (rule 7) and she will look
  in storage and the kitchen (ADR 025). Now: FETCH_ITEM "bring the player an item or material they
  ask for, from storage"; GIVE_FOOD "give the player food to eat, from her pack or the kitchen".
  Measured: the worst two groups come to 170 of 204 tokens.

### For the mod

- The direction tells her what she agreed to by swapping "herself" for "yourself" in the skill's
  wording, and nothing else: GIVE_ITEM ("from her own pack") and GO_HOME ("on her own") reach her as
  "you agreed to give the player something from her own pack". The swap should cover "her" and "she"
  as whole words; to do with the mod's wording update for v15.
- Left for the GIFTS review: "Juliette, give me one of your flowers?" is GIVE_ITEM, "give me a
  flower" GIVE_GIFT.

## FARM: HARVEST, PLANT, FEED_ANIMALS, BREED_ANIMALS, TEND_ANIMALS (2026-09-25)

Read: 950 lines. HARVEST 190 (80 written), PLANT 190 (77), FEED_ANIMALS 190 (76), BREED_ANIMALS 172
(59), TEND_ANIMALS 190 (75).

### Applied

- Materials asked for are FETCH_ITEM, food GIVE_FOOD (rule 7), wherever they are: "get the pumpkins"
  (was HARVEST); "get me some wool" (a generator core, with its wrappings), "get me wool", "wool pls"
  (were TEND_ANIMALS); "get milk", "Miriam, get some milk", "I need a bucket of milk for the cake,
  could you?" (were TEND_ANIMALS) to GIVE_FOOD. Lines naming the animal or the act stay: "get me a
  bucket of milk from the cow", "yo get wool from the sheep", "*holds out a bucket* Milk, please."
- The who-acts activity "get some wool" (TEND_ANIMALS) is now "shear the lambs".
- Bare hints with no ask (rule 9): "*looks at the empty pen* It's too quiet here.", "*smiles* Baby
  animals would cheer everyone up." (were BREED_ANIMALS) are nothing asked.
- Checked in the built catalogue: each line under its planned label, no duplicate keys, no text
  under two labels, every list otherwise unchanged; misindented lists left by the mover reflowed.
- From the independent review: "milk" alone reads as the drink as much as the act, reworded "go milk";
  "more pigs pls" and "more animals" name animals without the act, reworded "breed more pigs pls",
  "breed more animals". "*points at the garden* Flowers would be nice there." points, and stays PLANT.

### Fine

Harvesting, planting, feeding, breeding and tending lines ask in every form, and a line that points
at her or comes with a gesture is a request, as decided ("The farm is ready for harvest, Jonah.",
"*hands over a bag of seeds* The field's ploughed. Sow them?"). "get the wheat in" is the harvest
idiom and stays HARVEST.

## GOING: FOLLOW, WAIT, STOP, SHOW_ME, GO_HOME (2026-09-25)

Read: 912 lines. FOLLOW 190 (90 written), WAIT 180 (81), STOP 180 (87), SHOW_ME 172 (75), GO_HOME
190 (77).

### Decided with the user

- **A bare "wait" or "hold up" is conversation** ("wait, what?"), nothing asked; with a place it is
  WAIT ("wait here", "hold on right there").
- **A bare "never mind", "forget it", "leave it", "that's enough", "drop it" is conversation** too:
  STOP would end whatever task she is on. Naming the work or saying stop keeps it STOP ("never mind
  the wood", "that's enough fishing", "forget it, stop").
- **"stop following me" is STOP, "don't follow me" WAIT**, as they were: "stop ..." is always STOP.
- **"wait for me at home" is GO_HOME** (rule 6: she goes home first).
- "cut it out", "quit it", "knock it off" say stop in so many words and stay STOP.

### Applied

- Eleven lines relabelled as decided ("drop it" in two files), with the generator cores among them.
- **Going home together is FOLLOW** (LABELS.md's settled "let's head back home, follow me"): the
  who-acts templates made six GO_HOME lines like "let's head home together"; `dialogues_actor.py`
  now sends GO_HOME's "together" lines to FOLLOW (test_actor.py). No other skill's lines changed.
- Checked in the built catalogue: every line under its planned label, no duplicate keys, no text
  under two labels.
- The mover used for all these moves put a moved line before a "]" that begins its own line, which
  made the misindented `"...",],` lines; fixed and tried on a sample file.

### Fine

FOLLOW, SHOW_ME and GO_HOME read right: coming along is FOLLOW, leading the way SHOW_ME, going home
on her own GO_HOME. STOP's lines name the work or say stop. None of the play set's movement lines is
affected.

## ATTENTION and RESTING: FACE_PLAYER, LOOK_THERE, SIT, WATCH_SKY, BATH, SLEEP (2026-09-25)

Read: 1,132 lines. FACE_PLAYER 178 (69 written), LOOK_THERE 178 (81), SIT 196 (96), WATCH_SKY 194
(96), BATH 190 (94), SLEEP 196 (83).

### Applied

- A bare "look" is LOOK_THERE ("look!" at something), as "yo look" already was; it was FACE_PLAYER.
  "look at me", "over here" stay FACE_PLAYER.
- "oi, this way" is FOLLOW, as "come on, this way" is; it was FACE_PLAYER.
- A bare "clean up" is nothing asked (decided with the user): a bath and a chest-sort are both
  "cleaning up".
- Checked in the built catalogue; one data file changed.

### Fine

Looking at the player is FACE_PLAYER, glancing where the player points LOOK_THERE, sitting and
watching the sky together WATCH_SKY ("look at the stars with me"), a gesture of bedtime SLEEP
("*blows out the candle* Sleep well."). "rest" alone stays SLEEP, "rest here" SIT. The SIT/SLEEP
and LOOK_THERE/FACE_PLAYER confusions of the held-out set come from wording and contrast, not from
lines under the wrong label: none was found.

## PROTECTION: GUARD, DEFEND_ME, KEEP_WATCH, TAKE_SHELTER (2026-09-25)

Read: 688 lines. GUARD 172 (60 written), DEFEND_ME 172 (58), KEEP_WATCH 172 (60), TAKE_SHELTER 172
(56). The play set has none of these skills.

### Applied

- A bare "help me" or "yo help" is nothing asked, as "me ajuda" was decided: any help, not a fight.
  With danger named it stays DEFEND_ME ("zombies! help!", "Kagura, help me, they're attacking!").
- Watching over a thing or a place is GUARD, not KEEP_WATCH (her staying alert and warning the
  player while they rest): "watch my stuff", "Miriam, keep an eye on the door tonight".
- Verified in the built catalogue.

### Not applied, told to the user

"Only when said in so many words" (rule 7) is not extended to DEFEND_ME, though fighting is
dangerous: defending happens in emergencies, and "*screams* Creeper! Help!" has to work.

### Fine

Standing guard over a place is GUARD, fighting off what attacks the player DEFEND_ME ("back me up",
"cover me", "watch my back"), keeping watch while the player rests KEEP_WATCH, getting indoors
TAKE_SHELTER, gestures and scenes included.

## TOUCH: HUG, KISS, HOLD_HANDS, PET_ANIMAL (2026-09-25)

Read: 718 lines. HUG 178 (73 written), KISS 178 (68), HOLD_HANDS 172 (59), PET_ANIMAL 190 (91).

- "come here u" was HUG, while LABELS.md settles it as FOLLOW (coming to the player): now FOLLOW.
  Lines with a reason to hug stay HUG ("*opens arms* come here you", "I missed you! Come here!").
- "the kitten wants your attention, look at her" says look: LOOK_THERE, was PET_ANIMAL.
- "I need a hug" stays HUG: unlike "I'm starving" (cook? give food?), a need that names exactly
  what she would do leaves nothing to interpret.
- Fine: affection given to her is one she returns (rule 4), narrated or said; gestures ("*closes eyes
  and waits*", "*offers a hand* Take it?") are asks.

## PLAY: DANCE, SING, PUNCH_PLAYER; WAVE and BOW retired (2026-09-25)

Read: 552 lines of DANCE, SING, PUNCH_PLAYER, and WAVE's 172 and BOW's 172.

- **WAVE and BOW are retired** (ADR 024 in the mod: gestures come from her reply). Their written
  lines and cores join NONE, 119 of them ("wave at me" is talk, she answers with a wave); their
  generated wrappings are dropped, so NONE is not flooded with them. The gate's AFFECTION wording no
  longer lists "waving" (the gate is retired by ADR 024, but its wording is still exported). The Portuguese ones are talk.
  PLAY is DANCE, SING, PUNCH_PLAYER; the play-set scorer folds WAVE and BOW into nothing asked, and
  export_catalogue lists them retired (test_retired.py). No play line is WAVE or BOW.
- "do you dance", "do you know any songs" are questions about her (rule 10): talk.
- A bare "fight" is nothing asked: sparring or fighting monsters; "fight me" stays PUNCH_PLAYER.
- Fine: dancing and singing asked in every form, together included; sparring and playful shoves.
- Left in old experiment scripts (evaluate_two_stage.py, evaluate_play.py, oracle_category.py):
  their own WAVE entries; they are not part of the v15 pipeline.
- For the mod, with the v15 wording (found by the independent review): WAVE is a working skill there,
  not only a group entry. `SkillId` (its trigger phrases "say hello", "greet me", read by
  WeightedDecisionEngine; `implemented()`, `social()`, and into `retired()`), `SkillGroup.PLAY`,
  `DecisionOptions`, `SocialTask`, `TaskHandover`, `SkillResultMessages`, and the tests TaskHandoverTest,
  SkillOutcomesTest, SkillAftermathTest, DecisionOptionsTest, DecisionDirectionTest. The wave itself
  moves to the gesture path (ADR 024 step 2). The retired wording exported here is the approved v15
  one ("wave at the player"); the mod still says "wave or greet the player", so the contract test
  fails until the mod takes the v15 wording.

## GIFTS: GIVE_GIFT (2026-09-25)

Read: 172 lines (58 written).

- "it's my birthday today, you know..." (a generator indirect line, with its wrappings) is a hint
  with no ask (rule 9): nothing asked. "*My birthday* where's my present?", "It's our anniversary...
  anything for me?" ask, and stay.
- Flowers, left open from ITEMS, are consistent: what she already carries is GIVE_ITEM ("give me one
  of your flowers", "one of those flowers you're carrying"), a present is GIVE_GIFT ("give me a
  flower", "pick me a flower", "give me a flower from the garden"), as the descriptions say.
- Fine: presents asked in every form, gestures included ("*holds out hand* gift?").

## TALKING and BEYOND: nothing asked, and beyond her (2026-09-25)

Read: NONE 1,271 lines (every line that looks like an ask read one by one: 128), BEYOND 169 (84
written) and the Portuguese ones.

- NONE holds no request by mistake. What looks like an ask was decided so: gestures asked for (ADR
  024), "tell me how you feel" (SHOW_MOOD folded in), the GATHERING hints and animals, "help me",
  and the player's own plans ("I'll go chop some wood myself").
- The who-acts template "*I go to {}*" made "*I go to go back home*", "*I go to go hunting*": now
  "*I go back home*", "*I go hunting*". The module's docstring said the player's own bath was left
  out; what is left out is the play line's own words ("take a bath").
- "drown that zombie in the lake" was beyond her: fighting a monster is DEFEND_ME (rule 5).
- BEYOND otherwise follows rule 13, which now names all it holds (found by the independent review):
  theft, destroying property, weather and time, undoing death, digging to bedrock, beside hurting a
  person, building, flying, other worlds and making things appear. The option the models read lists
  fewer ("hurt a person, build, fly, travel to other worlds, make things appear"); widening it is a
  wording change, for the user, and the router has 12 tokens to spare.
- For the settings (step 5): SHOW_MOOD's folded requests are generated at full count, about 120
  variations of "tell me how you feel" in NONE; a third, as for EAT, may be enough.

## Generator fixes (step 4)

**Done (2026-09-25).** `roleplay.py` now leaves a piece out when it does not fit, so every line stays
whole: a request word only goes before a verb (`_hedge`: not before "let's", "you", "we", "i",
"eyes", "never", "don't", except "please let's" / "please don't"); an ending is dropped when it would
say something twice (" for me" after a "me" or "us" in the request, a second "please", a second
"would you?") or contradict the ask (`_trailer`: "i'll wait here" only for tasks she does away from
the player); a reason is drawn from those that fit (`_reason`: no hurry for resting and leisure, no
"i brought you something" when asking her to give, no "i want to show you something" with WAIT,
GO_HOME, SLEEP). Measured on the 5,056 generated lines: 300 broken before (126 request word before
"let's"/"you", 85 "me ... for me", 29 "please" twice, 60 "would you" twice), 0 now. test_roleplay.py
checks the generated lines (people's own lines read as written).

The independent review found more, fixed the same way: "would you?" after "do you think you could" or
"i need you to"; endings after a core that takes no request word ("let's make a deal, would you?");
hurried reasons with staying put (WAIT, GUARD, KEEP_WATCH, TAKE_SHELTER), or before "i'll wait here";
"i'll wait here" with GO_HOME and GIVE_FOOD, which she does not go off to do; "? i'm exhausted"
turning an order into a question ("hunt some pigs, i'm exhausted" now). The shape mix held: lines with
a request word 0.69 to 0.67, a trailer 0.40 to 0.35, a reason 0.37.

The findings as they were:

Counted across the whole catalogue:

- **"would you let's eat together"**: a hedge put before a "let's" core. 56 lines (TRADE 15,
  WATCH_SKY 13, DANCE 13, EAT 8, HOLD_HANDS 5, BATH 2).
- **"bring me some food for me"**: the " for me" trailer after a core that already has "me". 95 lines.
- **"please ... please", "will you ..., would you?"**: doubled politeness. 64 lines.
- **Doubled or contradicting wrappings of STOP and WAIT**: "can you you can stop cooking now", "will
  you stop cooking, i'll wait here", "wait for me by the well, i'll wait here".
- **Reasons that contradict the request**: "i brought you something, could you get me something to
  eat"; "roast this meat, we should get moving". Few; the reasons list needs a look.
