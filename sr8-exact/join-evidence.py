"""Reassemble release volumes and verify their individual and combined SHA-256 digests."""
import argparse
import hashlib
import json
from pathlib import Path


def restore(path):
    manifest = json.loads(path.read_text(encoding='utf-8'))
    name = manifest['name']
    if Path(name).name != name or any(mark in name for mark in ('/', '\\', ':')) or name in ('', '.', '..'):
        raise ValueError('Invalid archive name')
    target = path.with_name(name)
    partial = target.with_name(target.name + '.joining')
    combined = hashlib.sha256()
    count = 0
    with partial.open('xb') as output:
        for number, item in enumerate(manifest['parts'], 1):
            expected_name = f'{name}.part{number:03d}'
            if item['name'] != expected_name:
                raise ValueError(f'Unexpected part name or order: {item["name"]}')
            part = path.with_name(expected_name).read_bytes()
            if len(part) != item['bytes'] or hashlib.sha256(part).hexdigest() != item['sha256']:
                raise ValueError(f'Part digest or length mismatch: {expected_name}')
            output.write(part)
            combined.update(part)
            count += len(part)
        if not count or count != manifest['bytes'] or combined.hexdigest() != manifest['sha256']:
            raise ValueError('Combined archive digest or length mismatch')
    if target.exists():
        raise FileExistsError(target)
    partial.rename(target)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    print(restore(parser.parse_args().manifest))
