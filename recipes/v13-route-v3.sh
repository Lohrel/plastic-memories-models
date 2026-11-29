set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --out ../data/pool-v13.jsonl
$PY split.py ../data/pool-v13.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== router v3 $(date)"
$PY build_route_data.py --pool ../data/pool-v13.jsonl --out ../data/route-pool.jsonl
$PY split.py ../data/route-pool.jsonl ../data/route-train.jsonl ../data/route-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/route-train.jsonl --eval ../data/route-eval.jsonl --length 352 --head-length 272 --out ../checkpoints/route-v3
$PY export_student.py --checkpoint ../checkpoints/route-v3/model.pt --out ../checkpoints/route-v3 --length 352 --slots 16 --eval ../data/route-eval.jsonl
echo "== skills v13 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../checkpoints/clean-56m-v13
$PY export_student.py --checkpoint ../checkpoints/clean-56m-v13/model.pt --out ../checkpoints/clean-56m-v13 --length 320 --slots 16
echo "== done $(date)"
