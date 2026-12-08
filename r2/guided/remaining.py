"""Produce the next manifest by retaining every case without a completed result."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('logs', nargs='+', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    completed = set()
    for log in args.logs:
        for line in log.read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('case='):
                attrs = dict(field.split('=', 1) for field in line.split())
                if attrs['status'] == 'exhausted':
                    completed.add(attrs['case'])
    total = remaining = 0
    with args.out.open('x', encoding='ascii', newline='\n') as out:
        for line in args.manifest.read_text(encoding='utf-8-sig').splitlines():
            if line and not line.startswith('#'):
                total += 1
                if line.split('\t', 1)[0] not in completed:
                    out.write(line + '\n')
                    remaining += 1
    print(f'manifest={total} previously_exhausted={total-remaining} remaining={remaining}')


if __name__ == '__main__':
    main()
