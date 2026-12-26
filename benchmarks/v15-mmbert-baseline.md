# Benchmark v15-mmbert-baseline

Models: gate `../checkpoints/v15-mmbert-gate` (45.2 MB), router `../checkpoints/v15-mmbert-route` (45.7 MB), skills `../checkpoints/v15-mmbert-skills` (57.2 MB), tokenizer 34.4 MB (total 182.5 MB).
Latency (play set avg, 4 CPU threads): **50.5 ms/turn**.

## Play set

| bucket | right | share |
| --- | --- | --- |
| all | 183/200 | 0.915 |
| player lohrel | 157/171 | 0.918 |
| player zeh | 26/29 | 0.897 |
| request | 96/109 | 0.881 |
| seen | 13/13 | 1.000 |
| talk | 87/91 | 0.956 |
| unseen | 170/187 | 0.909 |

Still read wrong (expected, gate, group, read):

- NONE via COMPANY GIFTS+RESTING -> SIT | Don't be like that... okay, stand if you want. I brought you a present, it's a little bell used on temples.
- NONE via WORK ITEMS -> GIVE_ITEM | Food, I told you, it's the temple down the road leaving Duskendale, I provided him six months worthy of food, and he insisted on giving me this little bell.
- WAIT via WORK FOOD -> GIVE_FOOD | Here, now this is better, right? wait here, I'll get us something nice to eat.
- WAIT via TALKING - -> NONE | alright, wait here
- NONE via WORK FOOD -> COOK | oh, thanks! a nicely cooked steak.
- FOLLOW via COMPANY GOING -> WAIT | can you come here and stay by my side
- GIVE_FOOD via WORK ITEMS -> GIVE_ITEM | I want the cake that is in the chest, can you give it to me, please?
- FISH via TALKING - -> NONE | I want you to fish for me
- CHOP via WORK FOOD+PLAY -> PUNCH_PLAYER | *Hours later* Dude, I need some wood, would you mind chopping some?
- CHOP via WORK RESTING -> BATH | *After a good an relaxing morning bath* Nadia, I need you to cut some wood for us, can you do it?
- NONE via WORK GATHERING -> FISH | tell me if you catch any fish
- GIVE_FOOD via TALKING - -> NONE | Can I get some meat?
- GIVE_FOOD via WORK ITEMS -> FETCH_ITEM | Bruno, can you fetch me 16 apples from the chest back home?
- FISH via TALKING - -> NONE | what about fishing us a nice salmon?
- DANCE via TALKING - -> NONE | Do a little dance for me you beautiful man
- FETCH_ITEM via WORK ITEMS -> STORE_ITEM | love, there are two lanterns home, can you get them for me?
- CHOP via WORK ITEMS -> FETCH_ITEM | love, I'm fixing the bathroom door, can you chopp some wood for us?

## Watched lines

- ok  NONE -> NONE (via COMPANY -) | I'm stepped on mud... I'm going to take a bath.
- ok  EAT -> EAT (via WORK FOOD) | You should Eat too, the food is delicious
- ok  KISS -> KISS (via AFFECTION TOUCH) | Love you! *kiss*
- ok  EAT -> EAT (via WORK FOOD) | let's share a meal now, shall we?
- ok  FOLLOW -> FOLLOW (via COMPANY GOING) | *Some minutes later* Let's head back home, follow me.
- ok  CHOP -> CHOP (via WORK GATHERING) | Here is the tree, cut it down, please.
- MISS NONE -> FISH (via WORK GATHERING) | tell me if you catch any fish

## Held-out training lines (862, this pool's split)

- skills model within the right group: 0.998
- its top confusions: EAT -> GIVE_FOOD (2)
- router: 1.000
- its top confusions: 
