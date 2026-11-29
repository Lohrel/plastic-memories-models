set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --out ../data/pool-v10.jsonl
$PY split.py ../data/pool-v10.jsonl ../data/train.jsonl ../data/eval.jsonl 19
echo "== skills v10 $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../checkpoints/clean-56m-v10
$PY export_student.py --checkpoint ../checkpoints/clean-56m-v10/model.pt --out ../checkpoints/clean-56m-v10 --length 320 --slots 16
echo "== coarse v5 $(date)"
$PY build_gate_data.py --pool ../data/pool-v10.jsonl --out ../data/coarse-pool-v10.jsonl
$PY split.py ../data/coarse-pool-v10.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 224 --head-length 128 --out ../checkpoints/coarse-v5
$PY export_student.py --checkpoint ../checkpoints/coarse-v5/model.pt --out ../checkpoints/coarse-v5 --length 224 --slots 4 --eval ../data/coarse-eval.jsonl
echo "== done $(date)"
