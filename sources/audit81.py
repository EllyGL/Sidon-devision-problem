"""Audit the local copy of the authors' [81] witness, not an [82] solver."""
from collections import Counter
from hashlib import sha256
from itertools import chain, combinations, combinations_with_replacement
from pathlib import Path
import json


EXPECTED = '54010caaff2fc1de059dd933d7d8d4a7ada6926ccd3c6ab4c1abd393ccbe846a'


def collisions(row):
    sums = Counter(a+b for a, b in combinations_with_replacement(row, 2))
    return sum(v*(v-1)//2 for v in sums.values())


def run():
    p = json.loads(Path(__file__).with_name('paper81.json').read_text(encoding='utf-8'))
    digest = sha256(json.dumps(p, separators=(',', ':')).encode('ascii')).hexdigest()
    assert digest == EXPECTED
    assert len(p) == 8 and all(row == sorted(row) for row in p)
    assert all(type(x) is int for row in p for x in row)
    assert sorted(chain.from_iterable(p)) == list(range(1, 82))
    assert all(collisions(row) == 0 for row in p)
    assert all(len({b-a for a, b in combinations(row, 2)}) == len(row)*(len(row)-1)//2 for row in p)
    print('n=81, k=8; coverage, pair sums (including doubles), positive differences: PASS')
    print('class sizes:', [len(row) for row in p])
    print('within-class sums checked:', sum(len(row)*(len(row)+1)//2 for row in p))
    print('canonical SHA-256:', digest)
    for x in [82, 0]:
        counts = [collisions(row+[x]) for row in p]
        print(f'conflicts if inserting {x} in each original class, in order:', counts)
        assert all(counts)


if __name__ == '__main__':
    run()
