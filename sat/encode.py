"""Portable DIMACS generator. No search data, solver or third-party import."""
import argparse
import itertools
from contextlib import nullcontext
from pathlib import Path
import sys


def validate(n, k):
    if n < 1 or k < 1:
        raise ValueError('both n and k must be positive')


def var(i, c, k):
    """Point i=1..n and color c=1..k (point-major order)."""
    return (i - 1) * k + c


def same_sum_buckets(n):
    for s in range(2, 2*n + 1):
        yield [(a, s-a) for a in range(max(1, s-n), s//2 + 1)]


def shape(n, k):
    validate(n, k)
    h = sum(len(b)*(len(b)-1)//2 for b in same_sum_buckets(n))
    return n*k, n + n*k*(k-1)//2 + k + h*k, h


def clauses(n, k):
    validate(n, k)
    for i in range(1, n+1):
        vs = [var(i, c, k) for c in range(1, k+1)]
        yield vs
        for a, b in itertools.combinations(vs, 2):
            yield [-a, -b]
    for c in range(1, k+1):
        yield [var(i, c, k) for i in range(1, n+1)]
    for bucket in same_sum_buckets(n):
        for first, second in itertools.combinations(bucket, 2):
            edge = sorted(set(first + second))
            for c in range(1, k+1):
                yield [-var(i, c, k) for i in edge]


def header(n, k):
    nv, nc, _ = shape(n, k)
    return f'p cnf {nv} {nc}\n'.encode('ascii')


def line(clause):
    return (' '.join(map(str, clause)) + ' 0\n').encode('ascii')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('n', type=int)
    p.add_argument('k', type=int)
    p.add_argument('--out', type=Path, help='default: standard output')
    args = p.parse_args()
    with (args.out.open('wb') if args.out else nullcontext(sys.stdout.buffer)) as f:
        f.write(header(args.n, args.k))
        for cl in clauses(args.n, args.k):
            f.write(line(cl))
