"""Independent exhaustive replay of a per-class overlap restriction; no solver or search imports."""
import argparse, hashlib, itertools, json, time
from pathlib import Path


def sets_for(n, original, radius, targets=(9,10,11)):
    original=set(original); h=max(len(original)-radius,0); low=min(targets); high=max(targets)
    for anchor in itertools.combinations(sorted(original),h):
        # The anchor is precisely the smallest h retained original members.
        candidates=[x for x in range(1,n+1) if x not in original or (not anchor or x>anchor[-1])]
        initial={a+b for a,b in itertools.combinations_with_replacement(anchor,2)}
        if len(initial)!=h*(h+1)//2:continue
        def grow(chosen,sums,start):
            if len(chosen) in targets:yield sum(1<<(x-1) for x in chosen)
            if len(chosen)==high:return
            for i in range(start,len(candidates)):
                if len(chosen)+len(candidates)-i<low:break
                x=candidates[i]; new={x+y for y in chosen};new.add(x+x)
                if sums.isdisjoint(new):yield from grow(chosen+(x,),sums|new,i+1)
        yield from grow(anchor,initial,0)


def solve_labeled(allowed,left,uncovered):
    """At every branch try all rows of the least-supported class which still fit."""
    if not left:return () if not uncovered else None
    best=min(left,key=lambda c:len(allowed[c]));others=left-{best}
    for m in allowed[best]:
        if m&uncovered!=m:continue
        valid={c:[x for x in allowed[c] if not x&m] for c in others}
        if all(valid.values()):
            sol=solve_labeled(valid,others,uncovered^m)
            if sol is not None:return ((best,m),)+sol
    return None


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('seed',type=Path);p.add_argument('radius',type=int);p.add_argument('--reflect',action='store_true');p.add_argument('--log',required=True,type=Path);a=p.parse_args(); t=time.perf_counter();gs=json.loads(a.seed.read_text());n=82
    if a.reflect:gs=[[82-x for x in g] for g in gs]
    by={};row_hash=[];sizes=[9,10,11]
    for c,g in enumerate(gs):
        ms=sorted(sets_for(n,g,a.radius));assert len(ms)==len(set(ms));row_hash.append(hashlib.sha256(b''.join(m.to_bytes(11,'little') for m in ms)).hexdigest())
        for s in sizes:by[c,s]=[m for m in ms if m.bit_count()==s]
    total=0; skipped=0; finished=0
    for n11 in (2,3,4):
        for big in itertools.combinations(range(8),n11):
            for small in itertools.combinations([c for c in range(8) if c not in big],n11-2):
                total+=1; fam={c:by[c,11 if c in big else 9 if c in small else 10] for c in range(8)}
                if not all(fam.values()):skipped+=1;continue
                sol=solve_labeled(fam,set(range(8)),(1<<82)-1)
                if sol is not None:raise RuntimeError('Solution found: '+str(sorted(sol)))
                finished+=1
    out={'verified_restricted_exclusion':True,'n':82,'k':8,'radius_per_original_class':a.radius,'reflected':a.reflect,'types_n11':[2,3,4],'size_label_assignments':total,'empty_catalog':skipped,'exhausted':finished,'row_sha256_in_class_order':row_hash,'wall_s':time.perf_counter()-t}; print(json.dumps(out),flush=True);a.log.write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
