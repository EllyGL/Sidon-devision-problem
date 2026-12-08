"""Check stable shard membership and authentic [81] cover recovery."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: python -B test_manifest.py Guided.exe  or  python -B test_manifest.py mono Guided.exe')
    command = sys.argv[1:]
    command[-1] = str(Path(command[-1]).resolve())
    source = ROOT / 'sources' / 'paper81.json'
    with tempfile.TemporaryDirectory(dir=HERE) as directory:
        folder = Path(directory)
        args = [sys.executable, '-B', str(HERE / 'manifest.py'), str(source),
                '--type', '3', '--large', '3', '--freeze', '5', '--end', '1', '--pin9']

        def manifest(name, more=()):
            out = folder / name
            subprocess.run([*args, *more, '--out', str(out)], check=True)
            return out.read_text(encoding='ascii').splitlines()

        full = manifest('all.tsv')
        assert len(full) == len(set(full)) == 18 and full == manifest('again.tsv')
        parts = []
        for i in range(3):
            shard = manifest(f'p{i}.tsv', ('--shard', str(i), '--shards', '3'))
            assert all(int(line.split('\t', 1)[0], 16) % 3 == i for line in shard)
            parts.extend(shard)
        assert sorted(parts) == sorted(full)
        for line in full:
            digest, identity = line.split('\t', 1)
            assert hashlib.sha256(identity.encode('ascii')).hexdigest() == digest

        # With four entire seed classes pinned, reconstruct the other four from
        # scratch on [81]. Check actual pair sums with the project's verifier.
        solution = folder / 'solution.json'
        subprocess.run([*command, str(HERE / 'known81-four.tsv'), str(solution),
                        '45', '1000000000', '4000000', '1800000'], check=True)
        produced = json.loads(solution.read_text(encoding='ascii'))
        original = json.loads(source.read_text(encoding='utf-8-sig'))
        assert sorted(map(sorted, produced)) == sorted(map(sorted, original))
        subprocess.run([sys.executable, '-B', str(ROOT / 'verify.py'),
                        str(solution), '--n', '81'], check=True)
    print('PASS manifest sharding and reconstruction of the authentic [81] partition')


if __name__ == '__main__':
    main()
