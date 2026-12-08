#!/usr/bin/env bash
# Run manually in an allocated AutoDL terminal. The computational part stops after 600s;
# package installation and shutting down the billed instance are separate operations.
set -eu
ROOT=$(cd -- "$(dirname -- "$0")/../.." && pwd)
cd -- "$ROOT"
if [[ ${1:-} != --within-limit ]]; then
    exec timeout --kill-after=5s 600s bash "$ROOT/r2/global/autodl.sh" --within-limit
fi
command -v mcs >/dev/null || { echo 'Install Mono first: apt-get update && apt-get install -y mono-mcs mono-runtime'; exit 2; }
command -v mono >/dev/null
PYTHON=${PYTHON:-python3}
"$PYTHON" -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
mcs -optimize+ -out:r2/four/Gen.exe r2/four/Gen.cs
mcs -optimize+ -out:r2/global/Atlas.exe r2/global/Atlas.cs
mcs -optimize+ -out:r2/global/Batch.exe r2/global/Batch.cs
mono r2/global/Batch.exe --selftest
# Rebuild exactly the requested catalogs; compile in a newly unpacked, writable directory.
mono r2/four/Gen.exe 82 11 r2/four/r82.bin
mono r2/four/Gen.exe 82 10 r2/four/ten82.bin
"$PYTHON" -c "from pathlib import Path; import hashlib; p=Path('r2/four/ten82.bin'); assert p.stat().st_size==206994960 and hashlib.sha256(p.read_bytes()).hexdigest()=='06932c15084de55761e0f46a930f011f7c49c1ea2d4264b07a70b18541794afa', 'ten catalog mismatch'; q=Path('r2/four/r82.bin'); assert hashlib.sha256(q.read_bytes()).hexdigest()=='370fd3c479e8c335b486e4b8d6c6ec075549cf1a6e3f3c0ee5b5b7d17f699ad3','eleven catalog mismatch'"
"$PYTHON" -B r2/global/pilot.py --workers "${WORKERS:-16}" --ram-mib "${RAM_MIB:-24576}" --seconds 480 --samples 256 --nodes 3000000 --out "${OUT:-autodl-pilot}"
