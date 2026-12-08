#!/bin/bash
# Run from the allocated search directory with ./recover and catalogs in sidon82/r2/four.
set -eu
out=${1:-all81-confirmed}; mkdir "$out"
ids=()
for s in $(seq 0 15); do
    ./recover sidon82/r2/four/r82.bin sidon82/r2/four/ten82.bin "$s" 621365 16 >"$out/$s.jsonl" 2>"$out/$s.log" &
    ids+=("$!")
done
rc=0
for pid in "${ids[@]}"; do wait "$pid" || rc=1; done
if test "$rc" != 0; then exit 1; fi
tar czf "$out.tgz" "$out"
grep -h '^complete' "$out"/*.log
