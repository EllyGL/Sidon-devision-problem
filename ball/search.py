"""Certified local branch search; see README. Run from any directory. Python >=3.9."""
import argparse, functools, gzip, hashlib, json, platform, sys, time
from pathlib import Path


def points(mask):
    while mask:
        b = mask & -mask
        yield b.bit_length()  # point i = bit (i-1)
        mask ^= b


def bit(x): return 1 << (x-1)


@functools.lru_cache(32768)
def added(x, mask):
    # Every new bad edge arises from x+t = a+b for old a,b, and t old or x.
    g = list(points(mask)); xb = bit(x); enlarged = mask | xb; bad = []
    for i, a in enumerate(g):
        for b in g[i:]:
            t = a+b-x
            if t > 0 and bit(t) & enlarged:
                bad.append(xb | bit(t) | bit(a) | bit(b))
    return tuple(bad)


def packedge(e):
    xs = list(points(e)); return bytes(xs + [0]*(4-len(xs)))


class Cap(Exception): pass
class Found(Exception): pass


def attempt(groups, depth, out, deadline, nodecap):
    n = 1+sum(map(len,groups)); k=len(groups)
    masks=[sum(map(bit,g)) for g in groups]; nodes=0; found=None
    f = gzip.open(out,'wb',compresslevel=3); f.write(b'SB1'+bytes([n,k,depth]))
    emit=f.write; B=functools.lru_cache(65536)(packedge)

    def visit(bads, frozen, left):
        nonlocal nodes, found
        nodes += 1
        if nodes > nodecap or (nodes % 256 == 0 and time.perf_counter() >= deadline): raise Cap()
        if not bads:
            if all(masks):
                found=[list(points(m)) for m in masks]; raise Found()
            # In our experiments d < smallest initial class so this cannot happen.
            raise RuntimeError('empty class outside supported parameter range')
        eligible=[]
        for e in bads:
            m=e & ~frozen
            if not m:
                emit(b'\x01'+B(e)); return
            eligible.append((m.bit_count() if hasattr(int,'bit_count') else bin(m).count('1'),e,m))
        eligible.sort()
        used=0; cert=[]
        for _,e,m in eligible:
            if not used & m:
                used |= m; cert.append(e)
                if len(cert)>left:
                    emit(bytes([len(cert)])+b''.join(B(edge) for edge in cert)); return
        _,e,m=eligible[0]; emit(b'\0'+B(e))
        pinned=frozen
        for v in points(m):
            vb=bit(v); pinned |= vb
            src=next(i for i,s in enumerate(masks) if s & vb)
            kept=tuple(h for h in bads if not h & vb)
            masks[src] ^= vb
            for dst in range(k):
                if dst==src: continue
                gs=masks[dst]; nxt=kept+added(v, gs); masks[dst] |= vb
                visit(nxt,pinned,left-1)
                masks[dst]=gs
            masks[src] |= vb

    status='covered'
    try:
        for c in range(k):
            b=bit(n); prev=masks[c]; bad=added(n,prev); masks[c] |= b
            visit(bad,b,depth); masks[c]=prev
    except Found: status='candidate'
    except Cap: status='budget'
    finally: f.close()
    return status,nodes,found


def peak_mib():
    if sys.platform=='win32':
        import ctypes as ct
        from ctypes import wintypes as w
        class PM(ct.Structure):
            _fields_=[('cb',w.DWORD),('fault',w.DWORD)]+[(s,ct.c_size_t) for s in ('pws','ws','pqp','qp','pqnp','qnp','pf','ppf')]
        a=PM(); a.cb=ct.sizeof(a)
        if not ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(a),a.cb): raise OSError('GetProcessMemoryInfo')
        return a.pws/(1<<20)
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('seed',type=Path)
    p.add_argument('outdir',type=Path); p.add_argument('--radii',nargs='+',type=int,default=[4,6,8]);p.add_argument('--seconds',type=int,default=240);p.add_argument('--node-limit',type=int,default=2_000_000)
    a=p.parse_args(); groups=json.loads(a.seed.read_text(encoding='utf-8-sig')); n=1+sum(map(len,groups))
    if sorted(x for g in groups for x in g)!=list(range(1,n)) or n>255 or any(d<0 or d>=min(map(len,groups)) for d in a.radii): p.error('seed coverage, n<=255 and 0<=d<min size required')
    for g in groups:
        m=0
        for x in g:
            if added(x,m): p.error('seed is not Sidon')
            m |= bit(x)
    a.outdir.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter(); cpu=time.process_time(); rows=[]; total=0
    for depth in a.radii:
        t=time.perf_counter(); out=a.outdir / ('r%d.trace.gz'%depth)
        if t>=start+a.seconds or total>=a.node_limit: break
        status,nodes,solution=attempt(groups,depth,out,start+a.seconds,a.node_limit-total); total+=nodes
        row={'radius':depth,'status':status,'nodes':nodes,'wall_s':round(time.perf_counter()-t,6),'trace_bytes':out.stat().st_size}
        rows.append(row); print(json.dumps(row),flush=True)
        if solution:
            (a.outdir/'candidate.json').write_text(json.dumps(solution,indent=2),encoding='utf-8'); break
        if status!='covered': break
    log={'python':sys.version,'platform':platform.platform(),'command':[sys.executable]+sys.argv,'input_sha256':hashlib.sha256(a.seed.read_bytes()).hexdigest(),'order':'deterministic; no RNG','wall_s':time.perf_counter()-start,'cpu_s':time.process_time()-cpu,'peak_MiB':peak_mib(),'rows':rows}
    (a.outdir/'log.json').write_text(json.dumps(log,indent=2),encoding='utf-8')


if __name__=='__main__': main()
