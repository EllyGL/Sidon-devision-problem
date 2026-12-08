"""Overlap-row search, branching first on the rare size-11 rows, then exact-size MRV."""
import argparse, itertools, json, platform, sys, time
from pathlib import Path
from overlap import check, mask, peak_mib, points, rows


def solve(q,large,pattern,deadline,cap):
    n=82; K=8; calls=[0,0]; found=None
    sizes={}; high=[]
    for c,group in enumerate(q):
        for m in group:
            s=m.bit_count(); sizes.setdefault((c,s),[]).append(m)
            if s==11: high.append((c,m))
    required=[s for s in pattern if s!=11]; picked={}; candidate=[None]*K
    def budget():
        calls[0]+=1
        if (calls[0]&255)==1 and (time.perf_counter()>=deadline or calls[0]>cap):raise TimeoutError
    def place(used,todo,opts):
        nonlocal found
        budget()
        if not todo:
            assert used.bit_count()==n; found=[list(points(picked[c])) for c in range(K)];return True
        if len(todo)==1:
            c=next(iter(todo));m=((1<<n)-1)^used
            if m in opts[c]:picked[c]=m;found=[list(points(picked[j])) for j in range(K)];return True
            return False
        if len(todo)==2:
            a,b=sorted(todo,key=lambda c:len(opts[c]));rest=((1<<n)-1)^used
            for m in opts[a]:
                if not m&used and (rest^m) in opts[b]:
                    picked[a]=m;picked[b]=rest^m;found=[list(points(picked[j])) for j in range(K)];return True
            return False
        small=None;best=None;combined=0
        for c in todo:
            ok=[m for m in opts[c] if not m&used];
            if not ok:return False
            if small is None or len(ok)<len(small):small=ok;best=c
            for m in ok:combined|=m
        if (combined|used).bit_count()<n:return False
        for m in small:
            picked[best]=m
            if place(used|m,todo-{best},opts):return True
        return False
    def rem(used,cs):
        calls[1]+=1
        colors=sorted(set(range(K))-cs);s9=required.count(9)
        pool={(c,s):frozenset(m for m in sizes.get((c,s),[]) if not m&used) for c in colors for s in set(required)}
        for nine in itertools.combinations(colors,s9):
            opts={c:pool[c,9 if c in nine else 10] for c in colors}
            if all(opts.values()) and place(used,set(colors),opts):return True
        return False
    def rec(ids,left,used,cs):
        budget()
        if not left: return rem(used,cs)
        for j,(c,m) in enumerate(ids):
            if len(ids)-j<left:break
            if c not in cs and not used&m:
                picked[c]=m
                if rec(ids[j+1:],left-1,used|m,cs|{c}):return True
        return False
    try:status='witness' if rec(high,large,0,set()) else 'exhausted'
    except TimeoutError:status='budget'
    return {'status':status,'pattern':pattern,'nodes':calls[0],'large_families_visited':calls[1],'solution':found}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed-file',type=Path,default=Path(__file__).resolve().parents[2]/'sources/paper81.json');p.add_argument('--radius',type=int,required=True);p.add_argument('--reflect',action='store_true');p.add_argument('--seconds-per-type',type=float,default=60);p.add_argument('--cap-per-type',type=int,default=3_000_000);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    base=json.loads(a.seed_file.read_text()); assert check(base,81)['valid']; t=time.perf_counter();cpu0=time.process_time()
    if a.reflect:base=[sorted(82-x for x in g) for g in base]
    q=[rows(82,g,a.radius,9,11) for g in base]; gen=time.perf_counter()-t
    log={'generator_s':gen,'labels':len(q),'rows':[len(z) for z in q],'python':sys.version,'platform':platform.platform(),'command':[sys.executable]+sys.argv,'cases':[]}
    for large in [4,3,2]:
        start=time.perf_counter();r=solve(q,large,[11]*large+[10]*(10-2*large)+[9]*(large-2),start+a.seconds_per_type,a.cap_per_type);r['wall_s']=time.perf_counter()-start;log['cases'].append(r);print(r,flush=True)
        if r['solution']:
            assert check(r['solution'],82)['valid'];a.out.with_suffix('.witness.json').write_text(json.dumps(r['solution']));break
    log.update({'peak_MiB':peak_mib(),'wall_s':time.perf_counter()-t,'cpu_s':time.process_time()-cpu0});a.out.write_text(json.dumps(log,indent=2))
if __name__=='__main__':main()
