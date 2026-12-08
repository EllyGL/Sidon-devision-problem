"""Audit saved candidates with the parent project's independent checker.

Run `python -B report.py` from here after both searches have finished.
No search is launched. Writes summary.json and UTF-8 copies of the formal logs here.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('independent_sid_checker', here.parent / 'verify.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_log(path):
    raw = path.read_bytes()
    return raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')


def record(name, n, k):
    log = read_log(here / (name + '.log'))
    if n == 82:
        (here / (name + '.utf8.txt')).write_bytes(log.encode('utf-8'))
    header = next(line for line in log.splitlines() if line.startswith('version='))
    end = next(line for line in log.splitlines() if line.startswith('end '))
    fields = dict(re.findall(r'\b(\w+)=(\S+)', end))
    for key, value in list(fields.items()):
        if value.isdecimal() or (value.startswith('-') and value[1:].isdecimal()):
            fields[key] = int(value)
        elif re.fullmatch(r'\d+\.\d+', value):
            fields[key] = float(value)
    path = here / (name + '.json')
    groups = json.loads(path.read_text(encoding='utf-8-sig'))
    report = checker.check(groups, n, k)
    if report['issues'] or fields['best_collision_pairs'] != report['collision_count']:
        raise ValueError((name, fields, report))
    if n == 7 and (not report['valid'] or fields['best_old_hamming'] < 1):
        raise ValueError('toy repair failed to move original point')
    return {'name': name, 'header': header, 'reflected': 'reflect_81_or_seed=True' in log,
            'initial_scores_by_color': [int(x) for x in re.search(r'single_append_scores=([\d,]+)', log).group(1).split(',')],
            'sha256_of_candidate': sha(path), 'result': fields, 'independent_check': report}

if __name__ == '__main__':
    results = [record(a, n, k) for a, n, k in [('toy-tabu', 7, 2), ('toy-eject', 7, 2),
                                               ('direct-tabu', 82, 8), ('reflected-eject', 82, 8)]]
    out = {'algorithm_version': 'sr-repair-1.0',
           'seed_file_sha256': sha(here.parent / 'sources' / 'paper81.json'),
           'solver_source_sha256': sha(here / 'Repair.cs'), 'binary_sha256': sha(here / 'Repair.exe'),
           'checker_sha256': sha(here.parent / 'verify.py'), 'runs': results}
    (here / 'summary.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    for item in results:
        r, s = item['independent_check'], item['result']
        print(item['name'], 'steps', s['steps'], 'wall',s['wall_seconds'], 'peak_bytes',s['peak_working_set_bytes'],
              'valid', r['valid'], 'collisions', r['collision_count'], 'coverage_issues',r['issues'], r['collisions'])
