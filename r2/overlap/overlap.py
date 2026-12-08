"""Per-original-class intersection search. Python >=3.10, standard library."""
import argparse, hashlib, itertools as it, json, platform, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2])); from verify import check
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'ball')); from search import peak_mib


def mask(xs): return sum(1 << (x-1) for x in xs)


def points(m):
    while m:
        b=m&-m; yield b.bit_length(); m-=b


def rows(n,g,r,lo,hi):
    """Core is all retained old members; only new nonmembers may be inserted."""
    outside=sorted(set(range(1,n+1))-set(g)); result=[]
    def extend(cur,diff,allowed):
        s=len(cur)
        if s>=lo: result.append(mask(cur))
        if s>=hi or s+len(allowed)<lo: return
        valid=[]
        for x in allowed:
            add=0
            for y in cur:
                b=1 << abs(x-y)
                if b & (add|diff): break
                add |= b
            else: valid.append((x,add))
        for j,(x,a) in enumerate(valid):
            if s+len(valid)-j<lo: break
            extend(cur+(x,),diff|a,[v for v,_ in valid[j+1:]])
    for t in range(max(0,len(g)-r),len(g)+1):
        for core in it.combinations(g,t):
            dif=mask(abs(y-x) for x,y in it.combinations(core,2))<<1
            extend(core,dif,outside)
    return sorted(result)


class Limit(Exception): pass


def solve(n,q,types,node_limit,deadline):
    """Exact cover: one row per class, disjoint and covers every point. Bitsets index rows."""
    k=len(q); rows_all=[]; by=[0]*(n+k); sizes={}; raw=[[] for _ in by]; sl={}
    for c,qs in enumerate(q):
        for m in qs:
            i=len(rows_all); cols=tuple(x-1 for x in points(m))+(n+c,);rows_all.append(cols)
            for x in cols: raw[x].append(i)
            sl.setdefault(m.bit_count(),[]).append(i)
    # Build long masks in linear, not quadratic, time.
    width=(len(rows_all)+7)//8
    def bitset(ids):
        a=bytearray(width)
        for i in ids: a[i>>3] |= 1<<(i&7)
        return int.from_bytes(a,'little')
    by=list(map(bitset,raw)); szbits={s:bitset(ids) for s,ids in sl.items()}
    nodes=0; sol=None; stats={}; t_wall=time.perf_counter(); picked=[]
    def dfs(avail,live,need):
        nonlocal nodes,sol
        nodes+=1
        if nodes>node_limit or (nodes%64==1 and time.perf_counter()>=deadline): raise Limit
        if not live:
            sol=[None]*k
            for i in picked:
                cs=rows_all[i]; sol[cs[-1]-n]=[x+1 for x in cs[:-1]]
            return True
        best=-1; small=len(rows_all)+1
        for x in live:
            ok=by[x]&avail; count=ok.bit_count()
            if not count: return False
            if count<small: best=ok; small=count
        while best:
            b=best&-best; best-=b;i=b.bit_length()-1; cs=rows_all[i]; s=len(cs)-1
            bad=0
            for x in cs: bad|=by[x]
            if need[s]==1: bad|=szbits[s]
            need[s]-=1; picked.append(i)
            if dfs(avail&~bad,live.difference(cs),need):return True
            picked.pop();need[s]+=1
        return False
    try:
        for t in types:
            name=','.join(map(str,t)); need={s:t.count(s) for s in set(t)}; avail=0
            for s in need:avail|=szbits.get(s,0)
            before=nodes; yes=dfs(avail,set(range(n+k)),need); stats[name]={'nodes':nodes-before,'status':'witness' if yes else 'exhausted'}
            if yes: break
    except Limit: stats[name]={'nodes':nodes-before,'status':'budget'}
    return {'nodes':nodes,'detail':stats,'solution':sol,'solve_s':time.perf_counter()-t_wall}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=Path,default=Path(__file__).resolve().parents[2]/'sources/paper81.json');p.add_argument('--radius',type=int,required=True);p.add_argument('--reflect',action='store_true');p.add_argument('--seconds',type=float,default=180);p.add_argument('--node-limit',type=int,default=1200000);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); start=time.perf_counter(); cpu=time.process_time(); gs=json.loads(a.seed.read_text()); n=sum(map(len,gs))+1
    if n!=82 or not check(gs,81)['valid']:p.error('expected a verified [81] seed')
    if a.reflect:gs=[sorted(82-x for x in g) for g in gs]
    q=[rows(82,g,a.radius,9,11) for g in gs]; counts=[{s:sum(m.bit_count()==s for m in g) for s in (9,10,11)} for g in q]; gen=time.perf_counter()-start;print('rows',counts,'gen',gen,flush=True)
    types=[[11]*2+[10]*6,[11]*3+[10]*4+[9],[11]*4+[10]*2+[9]*2]
    r=solve(82,q,types,a.node_limit,start+a.seconds); r.update({'rows_by_size':counts,'row_digest':[hashlib.sha256(b''.join(m.to_bytes(11,'little') for m in g)).hexdigest() for g in q],'generate_s':gen,'wall_s':time.perf_counter()-start,'cpu_s':time.process_time()-cpu,'peak_MiB':peak_mib(),'python':sys.version,'platform':platform.platform(),'command':[sys.executable]+sys.argv,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'seed_sha256':hashlib.sha256(a.seed.read_bytes()).hexdigest()});a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,indent=2),encoding='utf-8'); print('nodes/status',r['nodes'],r['detail'],flush=True)
    if r['solution'] is not None:
        rep=check(r['solution'],82); print(rep); assert rep['valid']; a.out.with_suffix('.witness.json').write_text(json.dumps(r['solution']))
if __name__=='__main__':main()
