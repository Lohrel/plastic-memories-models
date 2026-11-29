# v14 (2026-09-25): +20 lines per skill in the user's own style (train/dialogues_lohrel.py) and the
# contrasts his play showed wrong. All three stages the mod runs: gate, router, skills.
set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --out ../data/pool-v14.jsonl
$PY split.py ../data/pool-v14.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== gate v8 $(date)"
$PY build_gate_data.py --pool ../data/pool-v14.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 256 --head-length 176 --out ../checkpoints/coarse-v8
$PY export_student.py --checkpoint ../checkpoints/coarse-v8/model.pt --out ../checkpoints/coarse-v8 --length 256 --slots 5 --eval ../data/coarse-eval.jsonl
echo "== router v4 $(date)"
$PY build_route_data.py --pool ../data/pool-v14.jsonl --out ../data/route-pool.jsonl
$PY split.py ../data/route-pool.jsonl ../data/route-train.jsonl ../data/route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/route-train.jsonl --eval ../data/route-eval.jsonl --length 352 --head-length 272 --out ../checkpoints/route-v4
$PY export_student.py --checkpoint ../checkpoints/route-v4/model.pt --out ../checkpoints/route-v4 --length 352 --slots 16 --eval ../data/route-eval.jsonl
echo "== skills v14 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../checkpoints/clean-56m-v14
$PY export_student.py --checkpoint ../checkpoints/clean-56m-v14/model.pt --out ../checkpoints/clean-56m-v14 --length 320 --slots 16
echo "== done $(date)"
