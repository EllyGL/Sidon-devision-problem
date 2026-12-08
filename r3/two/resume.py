"""Select unfinished Atlas IDs without changing their order."""
import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('logs', type=Path, nargs='+')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    exhausted = set()
    for path in args.logs:
        with path.open(encoding='utf-8-sig', newline='') as file:
            header = file.readline().rstrip('\r\n').split('\t')
            if header[:2] != ['id', 'status']:
                raise ValueError(f'bad result header in {path}')
            for raw in file:
                if not raw.endswith('\n'):
                    break
                row = next(csv.reader([raw], delimiter='\t'))
                if len(row) != len(header):
                    raise ValueError(f'incomplete result in {path}')
                if row[1] == 'exhausted':
                    exhausted.add(row[0])
    total = kept = 0
    with args.manifest.open(encoding='utf-8-sig') as source, args.out.open('x', encoding='ascii') as out:
        ids = set()
        for line in source:
            if not line.strip() or line.startswith('#'):
                continue
            ident = line.split('\t', 1)[0]
            if ident in ids:
                raise ValueError(f'duplicate case ID {ident}')
            ids.add(ident)
            total += 1
            if ident not in exhausted:
                out.write(line.rstrip('\r\n')+'\n')
                kept += 1
    print(f'manifest={total} exhausted={total-kept} remaining={kept}')


if __name__ == '__main__':
    main()
