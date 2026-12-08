"""Audit exact shard coverage and published positive control. Python 3.9+, standard library only."""
import argparse,json,re,hashlib
from pathlib import Path
N=621365

def canon(parts):return tuple(sorted(tuple(sorted(p)) for p in parts))
def mirror(parts):return canon([[82-x for x in p] for p in parts])
def key(parts):return min(canon(parts),mirror(parts))
def validate(parts):
    if sorted(map(len,parts))!=[9,9,10,10,10,11,11,11]:raise ValueError('wrong profile')
    if sorted(p for g in parts for p in g)!=list(range(1,82)):raise ValueError('invalid cover')
    for p in parts:
        if len({x+y for j,x in enumerate(p) for y in p[j:]})!=len(p)*(len(p)+1)//2:raise ValueError('invalid Sidon group')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);parser.add_argument('--full',action='store_true');parser.add_argument('--require-known',action='store_true');parser.add_argument('--paper',type=Path,default=Path(__file__).resolve().parents[2]/'sources'/'paper81.json');a=parser.parse_args()
    covered=bytearray(N);reps={};files=sorted(a.directory.glob('*.jsonl'));summ=re.compile(r'^complete start=(\d+) stop=(\d+) step=(\d+) cases=(\d+) tens=(\d+) pairs=(\d+) triples=(\d+) hits=(\d+) seconds=([\d.eE+-]+)$',re.M);sums=[0]*4
    if not files:raise ValueError('empty output directory')
    for f in files:
        log=f.with_suffix('.log').read_text(encoding='utf-8');m=summ.findall(log)
        if len(m)!=1 or 'ERROR' in log:raise ValueError(f'incomplete {f}')
        start,stop,step,cases,tens,pairs,triples,hits=map(int,m[0][:-1]);rg=range(start,stop,step)
        if not (0<=start<=stop<=N and len(rg)==cases):raise ValueError(f'invalid shard {f}')
        for j in rg:
            if covered[j]:raise ValueError(f'overlap {f} {j}')
            covered[j]=1
        found=0
        for line in f.read_text(encoding='utf-8').splitlines():
            x=json.loads(line);p=x['parts'];validate(p);c=x['case']
            if c not in rg:raise ValueError('case outside shard')
            rep=key(p);reps.setdefault(rep,set()).add(c);found+=1
        if found!=hits:raise ValueError(f'hits mismatch {f}')
        for k,v in enumerate((tens,pairs,triples,hits)):sums[k]+=v
    known=key(json.loads(a.paper.read_text(encoding='utf-8')));seen=known in reps
    if (a.require_known or a.full) and not seen:raise ValueError('missing published witness')
    if a.full and (sum(covered)!=N or len(reps)!=5 or any(len(v)!=1 for v in reps.values())):raise ValueError('incomplete catalog, unexpected multiplicity, or representative count')
    print(json.dumps({'covered':sum(covered),'tens':sums[0],'pairs':sums[1],'triples':sums[2],'raw_hits':sums[3],'representatives':len(reps),'published_recovered':seen,'cases_and_hashes':sorted((sorted(v),hashlib.sha256(json.dumps(k,separators=(',',':')).encode()).hexdigest()) for k,v in reps.items())},indent=2))
if __name__=='__main__':main()
