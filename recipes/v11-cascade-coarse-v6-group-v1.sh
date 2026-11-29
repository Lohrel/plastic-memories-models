set -e
cd ~/Projects/plastic-memories/models/train
PY=../.venv/bin/python
echo "== pool $(date)"
$PY build_data.py --massive-per-locale 8000 --out ../data/pool-cascade.jsonl
$PY split.py ../data/pool-cascade.jsonl ../data/train.jsonl ../data/eval.jsonl 10
echo "== stage 1: categories $(date)"
$PY build_gate_data.py --pool ../data/pool-cascade.jsonl --out ../data/coarse-pool.jsonl
$PY split.py ../data/coarse-pool.jsonl ../data/coarse-train.jsonl ../data/coarse-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/coarse-train.jsonl --eval ../data/coarse-eval.jsonl --length 256 --head-length 176 --out ../checkpoints/coarse-v6
$PY export_student.py --checkpoint ../checkpoints/coarse-v6/model.pt --out ../checkpoints/coarse-v6 --length 256 --slots 5 --eval ../data/coarse-eval.jsonl
echo "== stage 2: groups $(date)"
$PY build_group_data.py --pool ../data/pool-cascade.jsonl --out ../data/group-pool.jsonl
$PY split.py ../data/group-pool.jsonl ../data/group-train.jsonl ../data/group-eval.jsonl 0
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 6 --factorise 128 --pool ../data/group-train.jsonl --eval ../data/group-eval.jsonl --length 224 --head-length 128 --out ../checkpoints/group-v1
$PY export_student.py --checkpoint ../checkpoints/group-v1/model.pt --out ../checkpoints/group-v1 --length 224 --slots 6 --eval ../data/group-eval.jsonl
echo "== stage 3: skills $(date)"
$PY train_small.py --encoder jhu-clsp/mmBERT-small --layers 12 --factorise 128 --out ../checkpoints/clean-56m-v11
$PY export_student.py --checkpoint ../checkpoints/clean-56m-v11/model.pt --out ../checkpoints/clean-56m-v11 --length 320 --slots 16
echo "== done $(date)"
