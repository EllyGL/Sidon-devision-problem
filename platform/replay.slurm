#!/bin/bash
#SBATCH --job-name=sidon82-replay
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=00:10:00
#SBATCH --output=slurm-%j.out
# Manual optional replay only; do not submit on a GPU/paid queue without a budget.
# Submit from the extracted project root with an already provisioned Python env.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?submit from the project root}"
: "${SLURM_JOB_ID:?this file is for Slurm}"
PYTHON=${PYTHON:-python3}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out="platform/replay-${SLURM_JOB_ID}"
test ! -e "$out"
"$PYTHON" sat/run.py 82 8 --out "$out" --seed 8208 --conflicts 300000 --seconds 420
if test -f "$out/partition.json"; then
    "$PYTHON" verify.py --n 82 "$out/partition.json" > "$out/verification.json"
fi
