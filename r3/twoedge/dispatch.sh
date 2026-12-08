#!/bin/bash
# Start 2 workers now; 14 more when 64 completed t=3 logs are present. CPU quota is enforced by the host cgroup.
# 8 independently retryable queues x 2 workers. Each writes its own case journals/certificates.
set -eu
root=${1:-full-two}; three=${2:-full-three}; exe=${3:-./price-cert}; workers=()
for phase in $(seq 0 7); do
  (
    if ((phase>0)); then
      while :; do
        test ! -f "$three/VERIFIED-WITNESS.json" || exit 0
        if test -f "$three/63.tsv"; then
          ok=1
          for shard in $(seq 0 63); do
            test -s "$three/$shard.tsv" && tail -1 "$three/$shard.tsv" | grep -q '^# COMPLETE' || { ok=0; break; }
          done
          if ((ok)); then break; fi
        fi
        sleep 20
      done
    fi
    python3 run_full_two_cert.py --mode run --root "$root" --exe "$exe" --phase "$phase" --phases 8 --workers 2 --per-case 120 --passes 10
  ) >"$root/queue-$phase.log" 2>&1 &
  workers+=("$!")
done
rc=0; for p in "${workers[@]}"; do wait "$p" || rc=1; done
python3 run_full_two_cert.py --mode audit --root "$root" >"$root/sweep-audit.json"; cat "$root/sweep-audit.json"; exit "$rc"
