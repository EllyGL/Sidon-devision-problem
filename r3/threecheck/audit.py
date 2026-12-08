"""Audit threecheck coverage and compare every case, including zero-tail cases."""
import argparse
import re
import struct
from contextlib import ExitStack
from itertools import zip_longest
from pathlib import Path


FULL = 6_769_011
ROOTS = 30_075_449_689
TAILS = 1_357_176
ROW = struct.Struct('<HHH')


def require(test, message):
    if not test:
        raise ValueError(message)


def footer(line):
    return {key: int(value) for key, value in re.findall(r'(\w+)=([0-9]+)(?![0-9.])', line)}


def records(file):
    names = next(file).rstrip('\r\n').split('\t')
    seen_complete = False
    for raw in file:
        require(raw.endswith('\n'), 'truncated TSV line')
        if raw.startswith('# COMPLETE '):
            yield 'footer', footer(raw)
            seen_complete = True
            break
        require(not raw.startswith('#'), 'unexpected footer')
        fields = raw.rstrip('\r\n').split('\t')
        require(len(fields) == len(names), 'malformed TSV row')
        row = dict(zip(names, fields))
        require(row['status'] == 'exhausted', f"non-exhausted case {row['ordinal']}")
        metric = tuple(int(row[n]) for n in ('ordinal', 'i', 'j', 'k', 'root_tens', 'candidate_tails'))
        require(all(n >= 0 for n in metric) and int(row.get('valid_tails', 0)) == 0, 'invalid counters')
        yield 'row', metric
    require(seen_complete and not file.read().strip(), 'missing COMPLETE footer or trailing rows')


def audit(path, reference, ordinal_map):
    with ExitStack() as stack:
        file = stack.enter_context(path.open(encoding='ascii', newline=''))
        match = re.fullmatch(r'# threecheck-v1 source=(map|manifest) first=(\d+) stop=(\d+) step=(\d+) endpoint=0\r?\n',
                             file.readline())
        require(match, f'bad header: {path}')
        source = match.group(1)
        first, stop, step = map(int, match.groups()[1:])
        if source == 'map':
            require(0 <= first < stop <= FULL and 0 < step <= FULL, 'bad map range')
        else:
            require(first == 0 and step == 1, 'bad manifest range')
        ref_entries = None
        if reference:
            ref = stack.enter_context(reference.open(encoding='ascii', newline=''))
            require(ref.readline().startswith('# three-v1 endpoint=0 '), 'bad primary log header')
            ref_entries = records(ref)
        num = roots = tails = positive = 0
        for own, other in zip_longest(records(file), ref_entries) if ref_entries else ((x, None) for x in records(file)):
            require(own is not None and (ref_entries is None or other is not None), 'log length mismatch')
            tag, entry = own
            if tag == 'footer':
                expect_stop = stop if source == 'map' else num
                require(entry.get('stop') == expect_stop and entry.get('done') == num and
                        entry.get('root_tens') == roots and entry.get('candidate_tails') == tails and
                        entry.get('valid_tails') == 0, 'checker footer counters mismatch')
                if source == 'map':
                    require(num == 1 + (stop - first - 1) // step, 'checker map coverage mismatch')
                if other:
                    require(other[0] == 'footer' and other[1].get('done') == num, 'primary footer mismatch')
                continue
            ordinal, i, j, k, root, tail = entry
            require(ordinal == first + step * num and ordinal < stop and 0 <= i < j < k < 8214,
                    f'ordinal/triple mismatch at {ordinal}')
            if source == 'map' and ordinal_map:
                ordinal_map.seek(ROW.size * ordinal)
                require(ROW.unpack(ordinal_map.read(ROW.size)) == (i, j, k), f'map mismatch at {ordinal}')
            if ref_entries:
                require(other == own, f'primary differs at {ordinal}: {own} != {other}')
            roots += root
            tails += tail
            positive += tail > 0
            num += 1
    return (source, first, stop, step), (num, roots, tails, positive)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs', type=Path, nargs='+')
    p.add_argument('--reference', nargs='+', type=Path, help='primary logs, in matching order')
    p.add_argument('--map', type=Path, help='independent ordinal map')
    p.add_argument('--full', action='store_true', help='verify the full ordinal universe and totals')
    args = p.parse_args()
    require(args.reference is None or len(args.logs) == len(args.reference), 'one primary log per checker log')
    require(not args.full or args.map, 'full audit requires the independent ordinal map')
    ranges = []
    counts = [0] * 4
    with ExitStack() as stack:
        map_file = stack.enter_context(args.map.open('rb')) if args.map else None
        if map_file:
            require(args.map.stat().st_size == FULL * ROW.size, 'wrong ordinal map size')
        for path, reference in zip(args.logs, args.reference or [None] * len(args.logs)):
            span, metrics = audit(path, reference, map_file)
            ranges.append(span)
            counts = [a+b for a, b in zip(counts, metrics)]
    if args.full:
        require(all(s == 'map' for s, *_ in ranges), 'manifest logs cannot prove full coverage')
        if all(step == 1 for _, _, _, step in ranges):
            at = 0
            for _, start, stop, _ in sorted(ranges):
                require(at == start, 'overlap or gap in contiguous ordinal ranges')
                at = stop
            require(at == FULL, 'incomplete contiguous ranges')
        else:
            stride = ranges[0][-1]
            require(all(stop == FULL and step == stride for _, _, stop, step in ranges) and
                    sorted(start for _, start, _, _ in ranges) == list(range(stride)),
                    'incomplete, overlapping, or mixed stride ranges')
        require(tuple(counts[:3]) == (FULL, ROOTS, TAILS), 'full comparison totals mismatch')
    n, root, tails, positive = counts
    print(f'PASS cases={n} root_tens={root} candidate_tails={tails} zero_tail_cases={n-positive} full={args.full}')


if __name__ == '__main__':
    main()
