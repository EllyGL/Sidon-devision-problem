#!/bin/bash
#SBATCH --job-name=sidon82-pilot
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:15:00
#SBATCH --output=slurm-%j.out
# Run only on a user-authorized CPU allocation. No GPU or network requirement.
set -eu
cd "${SLURM_SUBMIT_DIR:?submit from unpacked sidon82 root}"
: "${SLURM_JOB_ID:?Slurm job id required}"
TYPE=${TYPE:-3}; SHARDS=${SHARDS:-1024}; IDX=${SLURM_ARRAY_TASK_ID:-0}
case "$TYPE" in 2|3) ;; *) exit 2;; esac
OUT="r2/output-${SLURM_JOB_ID}-${IDX}"; mkdir "$OUT"
G=r2/global
# Compiled EXEs are portable managed assemblies for Mono; sources are included.
mono "$G/Atlas.exe" 82 r2/four/r82.bin "$TYPE" "$SHARDS" "$IDX" 64 826209 "$OUT/cases.tsv" > "$OUT/manifest.log"
# Pre-generate ten82.bin ONCE with Gen.exe; never duplicate catalog work per array task.
mono "$G/Batch.exe" 82 r2/four/ten82.bin "$OUT/cases.tsv" "$OUT/results.tsv" "$OUT/witness.json" 600 2000000 > "$OUT/run.log"
if test -f "$OUT/witness.json"; then python3 verify.py --n 82 "$OUT/witness.json" > "$OUT/verification.json"; fi
