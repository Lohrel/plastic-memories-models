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

7. **Food asked for is GIVE_FOOD, wherever it is.** "Get me the golden carrot from the chest" is
   GIVE_FOOD, not FETCH_ITEM: she brings it for the player to eat. *(Review, 2026-09-25.)*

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

## Beyond her: BEYOND

13. **Asked, but no villager could.** Hurt a person or a villager, build, fly, travel to other worlds,
    make things appear. She says so.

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
| hello Nadia! | NONE | 12 (WAVE is a wave asked for: "wave at me") |
| is there anything to eat around here? | NONE | 10 (she answers from what her kitchen holds) |
| get me the golden carrot from the chest | GIVE_FOOD | 7 |
