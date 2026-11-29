set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --out ../data/pool-v4.jsonl
echo "== coarse v4 $(date)"
$PY build_gate_data.py --pool ../data/pool-v4.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 224 --head-length 128 --out ../checkpoints/coarse-v4
$PY export_student.py --checkpoint ../checkpoints/coarse-v4/model.pt --out ../checkpoints/coarse-v4 --length 224 --slots 4 --eval ../data/coarse-eval.jsonl
echo "== done $(date)"
