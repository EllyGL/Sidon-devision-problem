"""Check a *small* ordinary DIMACS CNF and text DRAT proof with stdlib only.
Slow by design: scan clauses for unit propagation; try RAT only if RUP fails.
Does not import the CNF generator, SAT bindings or any external checker.
"""
import argparse
from pathlib import Path


def require(test, message):
    if not test:
        raise ValueError(message)


def ints(words):
    vs = list(map(int, words))
    require(vs and vs[-1] == 0 and 0 not in vs[:-1], 'expected one clause ending in 0')
    return vs[:-1]


def cnf(path):
    db, nvars, nclauses = [], None, None
    for line in path.read_text(encoding='ascii').splitlines():
        w = line.split()
        if not w or w[0] == 'c':
            continue
        if w[0] == 'p':
            require(nvars is None and len(w) == 4 and w[1] == 'cnf', 'invalid header')
            nvars, nclauses = map(int, w[2:])
            require(nvars >= 0 and nclauses >= 0, 'negative count')
        else:
            vs = ints(w)
            require(nvars is not None and all(abs(v) <= nvars for v in vs), 'bad original literal')
            db.append(frozenset(vs))
    require(len(db) == nclauses, 'CNF size does not match header')
    return db


def rup(db, clause):
    # Set every literal of the candidate false; derive a contradiction by UP.
    true = {-v for v in clause}
    if any(-v in true for v in true):
        return True
    while True:
        size = len(true)
        for existing in db:
            if not true.isdisjoint(existing):
                continue
            free = [v for v in existing if -v not in true]
            if not free:
                return True
            if len(free) == 1:
                true.add(free[0])
        if len(true) == size:
            return False


def check(cnf_path, proof_path):
    db = cnf(cnf_path)
    counts = {'rup': 0, 'rat': 0, 'deletions': 0}
    for pos, text in enumerate(proof_path.read_text(encoding='ascii').splitlines(), 1):
        w = text.split()
        if not w or w[0] == 'c':
            continue
        delete = w[0] == 'd'
        vs = ints(w[int(delete):])
        c = frozenset(vs)
        if delete:
            require(c in db, f'line {pos}: deletion absent')
            db.remove(c)
            counts['deletions'] += 1
        else:
            if rup(db, c):
                counts['rup'] += 1
            else:
                require(vs, f'line {pos}: empty clause not RUP')
                pivot = vs[0]
                for d in db:
                    if -pivot in d:
                        require(rup(db, (c - {pivot}) | (d - {-pivot})), f'line {pos}: RAT failed')
                counts['rat'] += 1
            db.append(c)
            if not c:
                return counts
    raise ValueError('proof does not derive the empty clause')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cnf', type=Path)
    p.add_argument('proof', type=Path)
    a = p.parse_args()
    print('VERIFIED: empty clause derived.', check(a.cnf, a.proof))
