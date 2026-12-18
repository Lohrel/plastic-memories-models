# v15 (planned, not trained yet; English-only per 2026-11-28 target, ADR 028 keeps the gate).
# - fails fast on validate_data.py and all unit tests before spending GPU time
# - English-only (--locales en --no-translate): skips NLLB translation and non-English MASSIVE
# - gate v9 and router v5 train first; hard negatives are then mined by router v5 (same wording!)
# - 70% of skill examples shaped as the mod shows them, with mined hard negatives for talk and requests
# - export_student.py gets each stage's exact --head-length so export eval matches training/mod
set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== validate $(date)"
HF_HUB_OFFLINE=1 $PY validate_data.py
for t in test_*.py; do HF_HUB_OFFLINE=1 $PY "$t"; done
echo "== base pool (English-only, for gate and router) $(date)"
$PY build_data.py --locales en --no-translate --massive-per-locale 8000 --out ../data/pool-v15-base.jsonl
echo "== gate v9 $(date)"
$PY build_gate_data.py --pool ../data/pool-v15-base.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 256 --head-length 176 --out ../checkpoints/coarse-v9
$PY export_student.py --checkpoint ../checkpoints/coarse-v9/model.pt --out ../checkpoints/coarse-v9 --length 256 --head-length 176 --slots 5 --eval ../data/coarse-eval.jsonl
echo "== router v5 $(date)"
$PY build_route_data.py --pool ../data/pool-v15-base.jsonl --out ../data/route-pool.jsonl
$PY split.py ../data/route-pool.jsonl ../data/route-train.jsonl ../data/route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/route-train.jsonl --eval ../data/route-eval.jsonl --length 352 --head-length 272 --out ../checkpoints/route-v5
$PY export_student.py --checkpoint ../checkpoints/route-v5/model.pt --out ../checkpoints/route-v5 --length 352 --head-length 272 --slots 16 --eval ../data/route-eval.jsonl
echo "== mine hard negatives with router v5 $(date)"
$PY mine_negatives.py --route ../checkpoints/route-v5/model-int8.onnx --out ../data/tempts-v15.json
echo "== skills pool (with v15 hard negatives) $(date)"
$PY build_data.py --locales en --no-translate --massive-per-locale 8000 --tempts ../data/tempts-v15.json --out ../data/pool-v15.jsonl
$PY split.py ../data/pool-v15.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== skills v15 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --length 320 --head-length 220 --out ../checkpoints/clean-56m-v15
$PY export_student.py --checkpoint ../checkpoints/clean-56m-v15/model.pt --out ../checkpoints/clean-56m-v15 --length 320 --head-length 220 --slots 16
echo "== benchmark $(date)"
cp ../data/eval.jsonl ../data/eval-v15.jsonl
$PY benchmark.py --name v15 --gate ../checkpoints/coarse-v9 --route ../checkpoints/route-v5 --skills ../checkpoints/clean-56m-v15 --eval ../data/eval-v15.jsonl
echo "== done $(date)"
