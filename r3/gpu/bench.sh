#!/usr/bin/env bash
# From the repository, or upload the small files with same paths/arguments.
# One GPU, one host worker, 90s watchdog per execution stage. No full campaign.
set -euo pipefail
if [ "$#" -ne 5 ]; then echo 'usage: bash bench.sh check.cpp ten82.bin test-remain.tsv sample2.cert.gz NEW_DIR' >&2; exit 2; fi
here=$(dirname "$(realpath "$0")"); src=$(realpath "$1"); ten=$(realpath "$2"); mf=$(realpath "$3"); cert=$(realpath "$4"); mkdir "$5"; cd "$5"
python3 "$here/export_frontier.py" "$src" exporter.cpp
g++ -O3 -march=native -std=c++17 exporter.cpp -o exporter
${NVCC:-/usr/local/cuda/bin/nvcc} --version | tee nvcc.txt
${NVCC:-/usr/local/cuda/bin/nvcc} -O3 -std=c++17 -arch=sm_90 -Xcompiler=-march=native "$here/gpu.cu" -o t2gpu
gzip -dc "$cert" > sample.cert
/usr/bin/time -f 'prefix_s=%e cpu_user_s=%U cpu_sys_s=%S peak_kib=%M' -o host-time.txt timeout 90s ./exporter "$ten" "$mf" sample.cert frontier.bin | tee prefix.log
printf '%s  %s\n' d5f1df8c1b1ccfb4f1b5fd393b4354ac7cb5991656d20ca82d4ae4a62b8e686d frontier.bin | sha256sum -c -
/usr/bin/time -f 'full_gpu_control_and_run_s=%e cpu_user_s=%U cpu_sys_s=%S peak_kib=%M' -o gpu-time.txt timeout 90s ./t2gpu frontier.bin | tee gpu.log
sha256sum "$src" "$mf" "$cert" "$here/gpu.cu" "$here/export_frontier.py" > inputs.sha256
