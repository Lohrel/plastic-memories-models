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

## Generator fixes (step 4)

Counted across the whole catalogue:

- **"would you let's eat together"**: a hedge put before a "let's" core. 56 lines (TRADE 15,
  WATCH_SKY 13, DANCE 13, EAT 8, HOLD_HANDS 5, BATH 2).
- **"bring me some food for me"**: the " for me" trailer after a core that already has "me". 95 lines.
- **"please ... please", "will you ..., would you?"**: doubled politeness. 64 lines.
- **Reasons that contradict the request**: "i brought you something, could you get me something to
  eat"; "roast this meat, we should get moving". Few; the reasons list needs a look.
