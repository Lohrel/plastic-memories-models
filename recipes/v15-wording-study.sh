# v15 (2026-09-25, branch wording-v15): who-acts wording, actor contrast pairs, SHOW_MOOD folded into NONE,
# SHARE_MEAL folded into EAT. All three stages.
set -e
cd ~/laya-spike/train
PY=../.venv/bin/python
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --out ../data/pool-v15.jsonl
$PY split.py ../data/pool-v15.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== gate v8 $(date)"
$PY build_gate_data.py --pool ../data/pool-v15.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 256 --head-length 176 --out ../coarse-v9
$PY export_student.py --checkpoint ../coarse-v9/model.pt --out ../coarse-v9 --length 256 --slots 5 --eval ../data/coarse-eval.jsonl
echo "== router v4 $(date)"
$PY build_route_data.py --pool ../data/pool-v15.jsonl --out ../data/route-pool.jsonl
$PY split.py ../data/route-pool.jsonl ../data/route-train.jsonl ../data/route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/route-train.jsonl --eval ../data/route-eval.jsonl --length 352 --head-length 272 --out ../route-v5
$PY export_student.py --checkpoint ../route-v5/model.pt --out ../route-v5 --length 352 --slots 16 --eval ../data/route-eval.jsonl
echo "== skills v14 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../clean-56m-v15
$PY export_student.py --checkpoint ../clean-56m-v15/model.pt --out ../clean-56m-v15 --length 320 --slots 16
echo "== done $(date)"
