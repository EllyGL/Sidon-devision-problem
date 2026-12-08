"""Generate reproducible, intrinsically sharded fixed-class Sidon subproblems."""
import argparse
import hashlib
import itertools as it
import json
import random
import struct
from pathlib import Path
from time import perf_counter


PROFILES = {'2': (11, 11, 10, 10, 10, 10, 10, 10),
            '3': (11, 11, 11, 10, 10, 10, 10, 9)}


def sidon(group):
    distances = [b-a for a, b in it.combinations(sorted(group), 2)]
    return len(set(distances)) == len(distances)


def valid_seed(path):
    groups = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(groups, list) or len(groups) != 8 or any(
            not isinstance(g, list) or not g or any(type(x) is not int for x in g)
            or not sidon(g) for g in groups):
        raise ValueError(f'bad Sidon seed: {path}')
    if sorted(it.chain.from_iterable(groups)) != list(range(1, 82)):
        raise ValueError(f'seed must partition [81]: {path}')
    return tuple(sorted(tuple(sorted(g)) for g in groups))


def canonical(fixed):
    right = tuple(sorted(tuple(sorted(g)) for g in fixed))
    left = tuple(sorted(tuple(83-x for x in reversed(g)) for g in right))
    return min(right, left)


def acceptable(fixed, types, end):
    if any(len(g) < end + 9 and (1 in g or 82 in g) for g in fixed) and end:
        return False
    return all(sum(len(g) == k for g in fixed) <= types.count(k) for k in (9, 10, 11))


def load_rulers(path):
    raw = path.read_bytes()
    if len(raw) % 12:
        raise ValueError('truncated 11-class catalog')
    entries = []
    seen = set()
    for low, high in struct.iter_unpack('<QI', raw):
        mask = low | (high << 64)
        points = tuple(x for x in range(1, 83) if mask & (1 << (x-1)))
        if mask >> 82 or len(points) != 11 or mask in seen or not sidon(points):
            raise ValueError('invalid or repeated catalog 11-class')
        seen.add(mask)
        entries.append((mask, points))
    return entries


def pack(points):
    return sum(1 << (x-1) for x in points)


def fill_large(catalog, count, banned, start=0):
    if count == 0:
        yield ()
        return
    for index in range(start, len(catalog)):
        mask, points = catalog[index]
        if not mask & banned:
            for rest in fill_large(catalog, count-1, banned | mask, index+1):
                yield (points,) + rest


def slices(seed, args, types, catalog):
    end = args.end
    universe = set(range(1, 83))
    for orient in (seed, tuple(tuple(82-x for x in reversed(g)) for g in seed)):
        large = [g for g in orient if len(g) == 11]
        small = [g for g in orient if len(g) == 10 or (len(g) == 9 and args.pin9)]
        if args.fill:
            for pinned in it.combinations(large, args.large-args.fill):
                for rests in it.combinations(small, args.freeze-args.large):
                    base = pinned + rests
                    if not acceptable(base, types, end):
                        continue
                    banned = pack(it.chain.from_iterable(base))
                    compatible = [row for row in catalog if not row[0] & banned]
                    for addition in fill_large(compatible, args.fill, 0):
                        yield base + addition
            continue
        for anchor in it.combinations(large, args.large):
            for rests in it.combinations(small, args.freeze-args.large):
                base = anchor + rests
                if args.edits == 0:
                    if acceptable(base, types, end):
                        yield base
                    continue
                # Only one entire fixed 11-class is edited. Unchanged classes
                # are still pinned literally; all free classes are unrestricted.
                for i, group in enumerate(anchor):
                    literal = base[:i] + base[i+1:]
                    if not acceptable(literal, types, end):
                        continue
                    pool = sorted(universe.difference(*base))
                    if args.edits == 3:
                        banned = pack(it.chain.from_iterable(literal))
                        original = pack(group)
                        for mask, candidate in catalog:
                            if mask != original and not mask & banned:
                                yield literal + (candidate,)
                        continue
                    if len(pool) < args.edits:
                        continue
                    if args.edits == 1:
                        trials = it.product(it.combinations(group, 1), it.combinations(pool, 1))
                    else:
                        key = repr((args.seed, orient, base, i)).encode('ascii')
                        rng = random.Random(int.from_bytes(hashlib.sha256(key).digest(), 'big'))
                        trials = ((rng.sample(group, 2), rng.sample(pool, 2)) for _ in range(args.draws))
                    for drop, add in trials:
                        candidate = tuple(sorted(set(group).difference(drop).union(add)))
                        if sidon(candidate):
                            yield literal + (candidate,)


def main():
    start = perf_counter()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('seeds', nargs='+', type=Path)
    p.add_argument('--type', choices=PROFILES, required=True)
    p.add_argument('--large', type=int, required=True, help='number of fixed size-11 classes')
    p.add_argument('--freeze', type=int, required=True, help='total fixed classes')
    p.add_argument('--edits', type=int, choices=range(4), default=0,
                   help='0 literal; 1 exhaustive one-member; 2 seeded two-member; 3 replace whole class')
    p.add_argument('--catalog', type=Path, help='11-class catalog as little-endian <QI, bit0=point 1')
    p.add_argument('--fill', type=int, choices=range(4), default=0,
                   help='choose this many of the fixed 11-classes freely from the catalog')
    p.add_argument('--draws', type=int, default=1500, help='draws per base+class for --edits 2')
    p.add_argument('--end', type=int, choices=range(3), default=0, help='0 none; 1 endpoints must be in >=10; 2 in >=11')
    p.add_argument('--pin9', action='store_true', help='also consider freezing a seed 9-class for type 3')
    p.add_argument('--seed', type=int, default=8206)
    p.add_argument('--shard', type=int, default=0)
    p.add_argument('--shards', type=int, default=1)
    p.add_argument('--take', type=int, help='take at most this many ordered cases within shard')
    p.add_argument('--out', required=True, type=Path)
    args = p.parse_args()
    if not (0 <= args.shard < args.shards and 0 <= args.large <= int(args.type)
            and args.large <= args.freeze <= 7 and args.draws >= 1
            and (args.take is None or args.take >= 1) and (not args.edits or args.large >= 1)
            and (args.edits != 3 or args.catalog)
            and (not args.fill or (args.fill <= args.large and args.catalog and not args.edits))):
        p.error('invalid shard, limits or freeze counts')
    types = PROFILES[args.type]
    catalog = load_rulers(args.catalog) if args.edits == 3 or args.fill else ()
    keys = set()
    for path in args.seeds:
        seed = valid_seed(path)
        for raw in slices(seed, args, types, catalog):
            fixed = canonical(raw)
            keys.add('/'.join(','.join(map(str, g)) for g in fixed) or '-')
    size_csv = ','.join(map(str, types))
    candidates = []
    for key in keys:
        identity = f'82\t{size_csv}\t{key}\t{args.end}'
        h = hashlib.sha256(identity.encode('ascii')).hexdigest()
        if int(h, 16) % args.shards == args.shard:
            order = hashlib.sha256(f'{args.seed}|{h}'.encode('ascii')).hexdigest()
            candidates.append((order, h, identity))
    candidates.sort()
    with args.out.open('x', encoding='ascii', newline='\n') as file:
        for _, h, identity in candidates[:args.take]:
            file.write(f'{h}\t{identity}\n')
    print(f'catalog_rows={len(catalog)} unique_slices={len(keys)} shard_slices={len(candidates)} '
          f'emitted={len(candidates[:args.take])} wall_s={perf_counter()-start:.6f}')


if __name__ == '__main__':
    main()
