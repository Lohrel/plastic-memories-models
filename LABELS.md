# Labelling rules

What a line is labelled, decided with the user on 2026-09-25. Every training line is checked against
these (step 3 of the review); a line that fits no rule, or two, is reworded or dropped, not guessed.
The option wording the models read is in PROMPTS.md.

## Asked of her: the skill

1. **Any form of asking.** An order ("chop some wood"), a question ("can you chop some wood?"), a wish
   ("I'd love some firewood, would you?"), with or without a name, a greeting, a reason, a scene.
2. **Together counts.** "Let's take a bath", "we should go fishing", "let's eat together": she is asked
   along, so it is the skill (BATH, FISH, EAT).
3. **A suggestion is a request.** "You should eat", "you should rest", "you'd feel better after a
   bath": the player says she should, so it is the skill. *(Decided by the user.)*
4. **Affection given to her is one she returns.** "*I hug her*", "*kiss*", "*takes her hand*" are
   HUG, KISS, HOLD_HANDS: she answers in kind.
5. **Defending against monsters is DEFEND_ME.** "Kill that zombie!", "help me fight them off".
   Harming a person or a villager is beyond her. *(Decided by the user.)*
6. **One line, two asks: the one she would do now.** "Wait here, I'll get us something" is WAIT (the
   rest is his own plan). "Come here for a hug" is HUG (coming over is part of the hug).

7. **Things asked for are fetched; chopping, mining and hunting only when said.** Food asked for is
   GIVE_FOOD, wherever it is ("get me the golden carrot from the chest", "get me rabbit meat"): she
   looks in the kitchen. Materials asked for are FETCH_ITEM, wherever they are ("get me some logs",
   "go get wood from the forest", "get redstone"): she looks in storage. CHOP, PROSPECT and HUNT, which
   can be dangerous, start only when asked in so many words: chop, cut, fell, "take the axe"; mine,
   dig, "go down the mine"; hunt, kill an animal. Pointing at game or a tree, or handing her a tool, is
   not asking ("the forest is full of game", "*hands you a pickaxe* the mine awaits"): nothing asked.
   Meat named is food ("get me some mutton", GIVE_FOOD); an animal or game named without "hunt" is
   not ("there are deer in the woods, bring one back?", "go get a cow for dinner"): nothing asked.
   When storage has none, the player can ask her to chop or mine.
   *(Decided by the user, review of 2026-09-25.)*

## Nothing asked of her: NONE

8. **The player's own doings and plans.** "I'm going to take a bath", "I'll chop wood later", "*I sit
   by the fire*": nothing is asked of her, whatever activity is named.
9. **A hint about a need.** "I'm starving", "I'm so tired", "it's freezing": no skill starts. Her reply
   asks what the player wants ("something quick, or shall I cook?"). That is the dialogue's job,
   told to it by the mod, not the models'. *(Decided by the user.)*
10. **Questions about her or the world.** "How are you?", "are you hungry?", "where is the tavern?",
   "what's your name?": answered in words. (A question that asks her to act is rule 1.)
11. **Talk around a task already going.** "Tell me if you catch any fish", "nice swing!", "is the food
    ready?": what she is doing does not change.
12. **Reactions, thanks, greetings, scenes.** "Thank you!", "wow", "hello Nadia", "*Days later*".
    A scene followed by a request is the request (rule 1).
    A gesture asked for is talk too ("wave at me", "bow to me", "curtsy for the princess"): she
    answers, and the gesture comes from her reply (ADR 024 in the mod).

## Beyond her: BEYOND

13. **Asked, but no villager could, or would.** Hurt a person or a villager, steal, destroy what is
    someone's (burn, blow up), build, fly, travel to other worlds, change the weather or time, make
    things appear or undo death, dig to bedrock or through the world. She says so. Fighting a monster
    is DEFEND_ME (rule 5), even an odd way ("drown that zombie in the lake").

## Settled examples

| line | label | rule |
| --- | --- | --- |
| I'm going to take a bath. | NONE | 8 |
| let's take a bath in the onsen | BATH | 2 |
| You should eat too, the food is delicious | EAT | 3 |
| aren't you hungry? | NONE | 10 (a question; she answers, and may ask for food) |
| I'm starving | NONE | 9 (she asks what the player wants) |
| Love you! *kiss* | KISS | 4 |
| *I hug her* | HUG | 4 |
| kill that zombie! | DEFEND_ME | 5 |
| let's head back home, follow me | FOLLOW | 1 (GO_HOME is her going home on her own) |
| tell me if you catch any fish | NONE | 11 |
| come here u | FOLLOW | 1 (coming to the player) |
| hello Nadia! | NONE | 12 |
| wave at me | NONE | 12 (waving and bowing come from her reply, ADR 024) |
| is there anything to eat around here? | NONE | 10 (she answers from what her kitchen holds) |
| get me the golden carrot from the chest | GIVE_FOOD | 7 |
| now I need some wood, can you get it for me? | FETCH_ITEM | 7 (asks for wood; chopping is not said) |
| here I found a tree | NONE | 7, 12 (pointing at a tree is not asking) |
| the forest is full of game | NONE | 7 |
| quanto custa isso (how much is this?) | NONE | 10 (no trading for now) |
| me ajuda (help me) | NONE | 10 (any help; DEFEND_ME needs a fight) |
| wait | NONE | 12 (a bare "wait" is conversation; "wait here" is WAIT) |
| never mind | NONE | 12 (STOP would end her task; "never mind the wood" is STOP) |
| wait for me at home | GO_HOME | 6 (she goes home first) |
| let's head home together | FOLLOW | 2 (GO_HOME is on her own) |
| clean up | NONE | 12 (a bath or tidying a chest: she asks) |
| look | LOOK_THERE | 1 ("look!" at something; "look at me" is FACE_PLAYER) |
| help me | NONE | 10 (any help; "zombies! help!" is DEFEND_ME) |
| watch my stuff | GUARD | 1 (watching over a thing or a place) |
| fight | NONE | 12 (sparring or monsters; "fight me" is PUNCH_PLAYER) |
| do you dance | NONE | 10 |
