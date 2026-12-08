#!/bin/bash
set -eu
base=$(pwd); cd three-proof
python3 tails_build.py cpp three.cpp tail_export.cpp
g++ -O3 -march=native -std=c++17 tail_export.cpp -o tail_export
g++ -O3 -march=native -std=c++17 triple_map.cpp -o triple_map
./triple_map "$base/sidon82/r2/four/r82.bin" ordinals.bin
# Refuse partial shards. For the standard 64-shard primary run, validate every footer.
for trial in $(seq 1 180); do
  test ! -e "$base/full-three/VERIFIED-WITNESS.json" || exit 0
  ready=1
  for i in $(seq 0 63); do test -s "$base/full-three/$i.tsv" && tail -1 "$base/full-three/$i.tsv" | grep -q '^# COMPLETE' || { ready=0; break; }; done
  if test "$ready" = 1; then break; fi
  sleep 10
done
test "$ready" = 1
python3 tails_batch.py --exe ./tail_export --ten "$base/sidon82/r2/four/ten82.bin" --eleven "$base/sidon82/r2/four/r82.bin" --ordmap ordinals.bin --logs "$base/full-three" --out "$base/full-three-sidecar" --shards 64 --workers 5
