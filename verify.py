"""Independent certificate checker. Standard library; input = JSON array of arrays."""
import argparse
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def check(groups, n, k=8):
    """Return a JSON-serializable report. Group and position numbers start at 1."""
    if type(n) is not int or type(k) is not int or n < 1 or k < 1:
        raise ValueError('n and k must be positive integers')
    issues, conflicts, sizes, pair_counts = [], [], [], []
    occurs = defaultdict(list)
    if not isinstance(groups, list):
        issues.append({'kind': 'not_an_array'})
    else:
        if len(groups) != k:
            issues.append({'kind': 'group_count', 'actual': len(groups), 'expected': k})
        for g, values in enumerate(groups, 1):
            if not isinstance(values, list):
                issues.append({'kind': 'not_a_group', 'group': g})
                continue
            sizes.append(len(values))
            if not values:
                issues.append({'kind': 'empty_group', 'group': g})
            unique = set()
            for pos, x in enumerate(values, 1):
                if type(x) is not int:  # JSON true and 1.0 are not integer certificates
                    issues.append({'kind': 'not_integer', 'group': g, 'position': pos, 'value': x})
                    continue
                occurs[x].append([g, pos])
                unique.add(x)
            # Coverage duplicates are reported separately, not as fictitious equal pairs.
            buckets = defaultdict(list)
            for a, b in itertools.combinations_with_replacement(sorted(unique), 2):
                buckets[a + b].append([a, b])
            pair_counts.append(sum(map(len, buckets.values())))
            for s, pairs in sorted(buckets.items()):
                for first, second in itertools.combinations(pairs, 2):
                    conflicts.append({'group': g, 'sum': s, 'pairs': [first, second]})
    missing = sorted(set(range(1, n + 1)).difference(occurs))
    if missing:
        issues.append({'kind': 'missing', 'values': missing})
    for x, positions in sorted(occurs.items()):
        if x < 1 or x > n:
            issues.append({'kind': 'out_of_range', 'value': x, 'positions': positions})
        if len(positions) > 1:
            issues.append({'kind': 'duplicate', 'value': x, 'positions': positions})
    return {'valid': not issues and not conflicts, 'n': n, 'k': k,
            'sizes': sizes, 'pair_counts': pair_counts,
            'issues': issues, 'collision_count': len(conflicts), 'collisions': conflicts}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file', type=Path)
    ap.add_argument('--n', required=True, type=int)
    ap.add_argument('--k', default=8, type=int)
    args = ap.parse_args()
    try:
        report = check(json.loads(args.file.read_text(encoding='utf-8-sig')), args.n, args.k)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    sys.exit(main())
