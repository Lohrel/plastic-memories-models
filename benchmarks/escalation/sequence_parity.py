"""Run from train/. Hash every token sequence the pipeline builds for the play set, so two laya versions can be compared."""
import hashlib, json, sys
sys.path.insert(0, ".")
import laya, taxonomy
from laya.common import build_sequence
from transformers import AutoTokenizer
from catalogue import SKILLS
from build_route_data import ROUTES
from evaluate_cascade import INSTRUCTIONS, STAGE1, ROUTE, STAGE3, NOTHING

tok = AutoTokenizer.from_pretrained("jhu-clsp/mmBERT-small")
rows = [json.loads(l) for l in open("../data/play-eval.jsonl", encoding="utf-8") if l.strip()]
shapes = [("gate", taxonomy.CATEGORIES, STAGE1), ("router", ROUTES, ROUTE)]
shapes += [("skills:" + g, dict({s: SKILLS[s][0] for s in taxonomy.skills_in(g)}, **NOTHING), STAGE3) for g in taxonomy.GROUPS]
digest, count = hashlib.sha256(), 0
for row in rows:
    for name, options, (length, head, _) in shapes:
        ids, markers = build_sequence(tok, row["text"], {"t": "choice", "ins": INSTRUCTIONS, "crit": options},
                                      max_len=length, head_max_len=head)
        digest.update(json.dumps([name, list(map(int, ids)), list(map(int, markers))]).encode())
        count += 1
print("laya", laya.__version__, "sequences", count, "sha256", digest.hexdigest())
