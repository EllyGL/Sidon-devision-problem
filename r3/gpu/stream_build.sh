#!/usr/bin/env bash
# usage: bash stream_build.sh /path/to/twoedge/check.cpp /new/build-dir
set -euo pipefail
here=$(dirname "$(realpath "$0")"); src=$(realpath "$1"); python3 "$here/make_stream.py" "$src" "$2"; cd "$2"
g++ -O3 -march=native -std=c++17 -c prefix.cpp -o prefix.o
${NVCC:-/usr/local/cuda/bin/nvcc} -O3 -std=c++17 -arch=sm_90 -Xcompiler=-march=native -c stream.cu -o stream.o
${NVCC:-/usr/local/cuda/bin/nvcc} -O3 -arch=sm_90 stream.o prefix.o -o streamcheck
g++ -O3 -march=native -std=c++17 "$src" -o cpucheck
sha256sum prefix.cpp stream.cu streamcheck cpucheck > build.sha256
