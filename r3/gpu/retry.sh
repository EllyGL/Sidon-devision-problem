#!/bin/bash
set -euo pipefail
base=$(pwd); cd gpu-results-parent/probe
python3 "$base/time_probe.py" host-time.txt timeout 90 ./exporter "$base/sidon82/r2/four/ten82.bin" "$base/sample2.tsv" sample.cert frontier.bin | tee prefix.log
printf '%s  %s\n' d5f1df8c1b1ccfb4f1b5fd393b4354ac7cb5991656d20ca82d4ae4a62b8e686d frontier.bin | sha256sum -c -
python3 "$base/time_probe.py" gpu-time.txt timeout 90 ./t2gpu frontier.bin | tee gpu.log
tar czf "$base/gpu-final.tgz" host-time.txt gpu-time.txt gpu.log prefix.log nvcc.txt
