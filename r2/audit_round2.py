"""Check second-round artifacts without starting any new search. Use normal Python (without -O)."""
import argparse
import csv
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import check


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def rows(stem):
    with (HERE / 'global' / (stem + '.tsv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def manifest(stem):
    out={}
    for line in (HERE / 'global' / (stem+'.tsv')).read_text(encoding='utf-8-sig').splitlines():
        key,n,profile,groups,end=line.split('\t'); fixed=[list(map(int,g.split(','))) for g in groups.split('/')]; xs=[x for g in fixed for x in g]
        require(all(len(g)==11 and len({a+b for j,a in enumerate(g) for b in g[j:]})==66 for g in fixed),'bad fixed class')
        require(key not in out and len(set(xs))==len(xs) and all(1<=x<=82 for x in xs),'invalid or duplicate ID');out[key]=fixed
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--all-residuals',action='store_true');a=p.parse_args()
    if not __debug__:raise ValueError('Run checks without python -O')
    old=json.loads((HERE/'overlap/xiu80.json').read_text());require(check(old,80)['valid'],'bad [80] witness'); print('[80] witness verified (440 pairs).',flush=True)
    subprocess.run([sys.executable,'-B',str(HERE/'four/verify_residuals.py'),'--stride','1' if a.all_residuals else '499'],check=True)
    for d in ('direct','ref'):
        q=json.loads((HERE/f'overlap/log/rare-{d}-4.json').read_text());r=json.loads((HERE/f'overlap/log/checked-{d}-4.json').read_text())
        require(len(q['cases'])==3 and all(c['status']=='exhausted' for c in q['cases']),'unfinished overlap search');require(r['verified_restricted_exclusion'] and r['size_label_assignments']==728 and r['radius_per_original_class']==4 and r['reflected']==(d=='ref'),'mismatched independent replay')
    cases=manifest('wide3'); final={r['id']:r['status'] for r in rows('wide3-results')}; final.update({r['id']:r['status'] for r in rows('wide3-tail')});require(final.keys()==cases.keys() and len(final)==192 and set(final.values())=={'exhausted'},'bad 192-case ledger')
    pairs=manifest('sample2'); deep={r['id']:r['status'] for r in rows('deep2')};require(deep.keys()==pairs.keys() and set(deep.values())=={'budget'},'bad two-class budget ledger');low=rows('low2-results');require(len(low)==1 and low[0]['id'] in pairs and low[0]['status']=='exhausted','missing completed two-class case')
    print('Overlap replay summaries agree on both directions. Structural samples: all 192 triples completed; 1/8 pairs completed after retries.')
    print('Global [82] eight-color decision: OPEN. Full coverage of all pairs/triples is not present.')

if __name__=='__main__':main()
