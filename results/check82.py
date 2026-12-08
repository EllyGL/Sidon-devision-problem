"""Independent 82/8 certificate check. Standard library only; no search catalogs."""
import json, hashlib, sys
from pathlib import Path

def verify(p):
    raw=Path(p).read_bytes(); groups=json.loads(raw); seen=set(); rows=[]
    if type(groups) is not list or len(groups)!=8:raise ValueError('expected 8 groups')
    for g in groups:
        if type(g) is not list or not g or any(type(x) is not int or x not in range(1,83) or x in seen for x in g) or len(set(g))!=len(g): raise ValueError('bad point or repeated point')
        seen.update(g); sums=set(); diffs=set()
        for i,x in enumerate(g):
            for j in range(i+1):
                s=x+g[j]
                if s in sums:raise ValueError(f'repeated sum {s} in {g}')
                sums.add(s)
                if j!=i:
                    d=abs(x-g[j])
                    if d in diffs:raise ValueError(f'repeated difference {d} in {g}')
                    diffs.add(d)
        rows.append({'size':len(g),'distinct_unordered_sums':len(sums),'distinct_positive_differences':len(diffs)})
    if seen!=set(range(1,83)):raise ValueError('not an exact cover')
    return {'valid':True,'covered':len(seen),'total_unordered_pairs':sum(x['distinct_unordered_sums'] for x in rows),'groups':rows,'sha256':hashlib.sha256(raw).hexdigest()}
if __name__=='__main__':print(json.dumps(verify(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name('witness82.json')),indent=2))
