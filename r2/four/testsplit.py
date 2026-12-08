import itertools
from pathlib import Path

def solve(p):
    # Enumerate one 9-subset; the other is its complement. Different from difference DFS.
    ix=range(18); clauses=[]
    for a,b in itertools.combinations_with_replacement(ix,2):
        for c in range(a+1,b):
            z=p[a]+p[b]-p[c]
            if z<p[c] or z not in p:continue
            d=p.index(z);clauses.append((1<<a)|(1<<b)|(1<<c)|(1<<d))
    for t in itertools.combinations(range(1,18),8):
        s=1+sum(1<<j for j in t)
        if all((s&c) not in (0,c) for c in clauses):return True
    return False
for row in Path('split-test.log').read_text(encoding='utf-8-sig').splitlines()[:20]:
    p,v=row.split(':');assert solve(list(map(int,p.split(','))))==bool(int(v)),row
print('20 random 18-point 9+9 decisions agree with brute-force equal-sum supports')
