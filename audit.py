"""Recheck deliverables without running any new search or requiring a SAT solver."""
from pathlib import Path
import hashlib, importlib.util, json
from verify import check

ROOT=Path(__file__).resolve().parent


def load(name,relpath):
    spec=importlib.util.spec_from_file_location(name,ROOT/relpath)
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def insist(ok,message):
    if not ok: raise ValueError(message)


def data(relpath): return json.loads((ROOT/relpath).read_text(encoding='utf-8-sig'))


def main():
    seed=data('sources/paper81.json'); q=check(seed,81)
    insist(q['valid'],'invalid 81-point data')
    print('paper81: verified; sizes',q['sizes'],'; pairs',sum(q['pair_counts']))
    q=check(data('sat/results/n7/partition.json'),7,2); insist(q['valid'],'invalid 7-point data')
    print('[7], k=2: verified SAT witness')
    proof=load('sat_proof_checker','sat/check_proof.py')
    enc=load('cnf_generation','sat/encode.py'); small=enc.header(8,2)+b''.join(map(enc.line,enc.clauses(8,2)))
    saved=ROOT/'sat/results/n8/input.cnf'; insist(small==saved.read_bytes(),'saved [8] DIMACS is not model(8,2)')
    print('[8], k=2: independent DRAT check',proof.check(saved,ROOT/'sat/results/n8/proof.drat'))
    ball=load('local_proof_checker','ball/check.py')
    z=ball.check(ROOT/'sources/paper81.json',8,ROOT/'ball/run/r8.trace.gz'); print('certified local exclusion:',z)
    print('full [82], k=8:')
    runs={row['name']:row for row in data('repair/summary.json')['runs']}
    for label in ['direct-tabu','reflected-eject']:
        groups=data('repair/'+label+'.json'); r=check(groups,82)
        insist(r==runs[label]['independent_check'] and not r['issues'] and r['collision_count']==runs[label]['result']['best_collision_pairs'],'repair log / data mismatch')
        print(label, 'VALID' if r['valid'] else 'REJECTED', 'coverage/format errors=',r['issues'],'equal-pair witnesses=',r['collisions'])
    blind=data('sat/results/n82/run.json')
    h=hashlib.sha256(enc.header(82,8))
    for clause in enc.clauses(82,8): h.update(enc.line(clause))
    insist(h.hexdigest()==blind['dimacs_sha256'],'[82] model differs from search input'); print('full DIMACS digest:',h.hexdigest())
    print('unseeded solver status:',blind['status'],'; budget',blind['conflict_limit'],'conflicts /',blind['wall_limit_s'],'seconds')
    if blind['status']=='SAT_CANDIDATE':
        r=check(data('sat/results/n82/partition.json'),82); insist(r['valid'],'blind candidate failed verification'); print('blind witness VERIFIED')
    elif blind['status'].startswith('UNKNOWN'):
        print('No global conclusion from the blind run.')
    else:
        print('A solver status alone is not a checked conclusion.')


if __name__=='__main__': main()
