"""Independent, solver-free checker for SB1 local refutations (no imports from the search)."""
import argparse, gzip, itertools, json, sys
from pathlib import Path


def need(ok, msg):
    if not ok: raise ValueError(msg)


def is_bad(xs):
    # 4 distinct in order: only extremes and middle can sum equally.
    # 3 distinct in order: only the middle can be repeated.
    if len(xs)==3: return xs[0]+xs[2]==2*xs[1]
    return len(xs)==4 and xs[0]+xs[3]==xs[1]+xs[2]


def check(seed, radius, trace):
    groups=json.loads(Path(seed).read_text(encoding='utf-8-sig')); k=len(groups); pts=sum(groups,[]); n=len(pts)+1
    need(sorted(pts)==list(range(1,n)), 'seed is not a partition'); need(0<=radius<n and n<=255,'range')
    col=[0]*(n+1)
    for c,g in enumerate(groups):
        for x in g: col[x]=c
    count=0
    with gzip.open(trace,'rb') as f:
        def take(number):
            b=f.read(number); need(len(b)==number,'truncated proof'); return b
        need(take(6)==b'SB1'+bytes([n,k,radius]),'header mismatch')
        def edge():
            raw=take(4); xs=list(raw[:3] if raw[3]==0 else raw)
            need(1<=min(xs)<=max(xs)<=n and xs==sorted(set(xs)) and is_bad(xs), 'not a forbidden set')
            need(all(col[x]==col[xs[0]] for x in xs), 'edge is not monochromatic'); return xs
        def visit(fixed, left):
            nonlocal count
            count+=1; tag=take(1)[0]
            if tag==0:
                xs=edge(); move=[x for x in xs if x not in fixed]
                need(move and left>0, 'invalid split')
                fixed=fixed.copy()
                for x in move:
                    fixed.add(x)  # first vertex of edge whose final color differs
                    old=col[x]
                    for c in range(k):
                        if c!=old:
                            col[x]=c; visit(fixed,left-1)
                    col[x]=old
            else:
                used=set()
                for _ in range(tag):
                    movable=set(edge())-fixed
                    if not movable:
                        need(tag==1,'fully fixed leaf code'); return
                    need(movable.isdisjoint(used),'same recolor can break both edges'); used.update(movable)
                need(tag>left,'not enough independent forced changes')
        for c in range(k):
            col[n]=c; visit({n},radius)
        need(not f.read(1),'trailing bytes')
    return {'checked':True,'n':n,'k':k,'max_old_recolors':radius,'root_colors':k,'tree_nodes':count}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('seed');p.add_argument('radius',type=int);p.add_argument('trace');a=p.parse_args()
    try: print(json.dumps(check(a.seed,a.radius,a.trace)))
    except (ValueError, OSError, EOFError) as err: sys.exit('INVALID: '+str(err))
