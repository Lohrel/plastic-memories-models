# Benchmark v14-shipped

Models: gate `/home/lohrel/Projects/plastic-memories/models/checkpoints/coarse-v7`, router `/home/lohrel/Projects/plastic-memories/models/checkpoints/route-v4`, skills `/home/lohrel/Projects/plastic-memories/models/checkpoints/clean-56m-v14`.

## Play set

| bucket | right | share |
| --- | --- | --- |
| all | 170/179 | 0.950 |
| player lohrel | 144/151 | 0.954 |
| player zeh | 26/28 | 0.929 |
| request | 88/95 | 0.926 |
| seen | 11/11 | 1.000 |
| talk | 82/84 | 0.976 |
| unseen | 159/168 | 0.946 |

Still read wrong (expected, gate, group, read):

- SIT via COMPANY - -> NONE | Here is a good place to sit.
- FOLLOW via TALKING - -> NONE | I have found some abandoned tools used in temples, follow me so I can show you
- SIT via COMPANY - -> NONE | *We head back home* Wow... today was tiring, let's sit down to rest
- NONE via WORK PROTECTION -> GUARD | I already have my gear, you need to protect yourself first
- GIVE_FOOD via WORK ITEMS -> GIVE_ITEM | I want the cake that is in the chest, can you give it to me, please?
- DANCE via TALKING - -> NONE | let's dance my friend! the music is incredible!
- NONE via COMPANY RESTING -> BATH | I'm stepped on mud... I'm going to take a bath.
- EAT via TALKING - -> NONE | You should Eat too, the food is delicious
- KISS via AFFECTION - -> NONE | Love you! *kiss*

## Watched lines

- MISS NONE -> BATH (via COMPANY RESTING) | I'm stepped on mud... I'm going to take a bath.
- MISS EAT -> NONE (via TALKING -) | You should Eat too, the food is delicious
- MISS KISS -> NONE (via AFFECTION -) | Love you! *kiss*
- MISS EAT -> SHARE_MEAL (via WORK FOOD) | let's share a meal now, shall we?
- ok  FOLLOW -> FOLLOW (via COMPANY GOING) | *Some minutes later* Let's head back home, follow me.
- ok  CHOP -> CHOP (via WORK GATHERING) | Here is the tree, cut it down, please.
- ok  NONE -> NONE (via WORK -) | tell me if you catch any fish

## Held-out training lines

Not measured: this pool's held-out split no longer exists.
