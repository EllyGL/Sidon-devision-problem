"""Certify that a set of completed output journals covers all expected case ordinals.
No merging of partial runs. A completed attempt is selected explicitly per shard.
Optionally cross-check the 192 wide3 keys, root sizes and statuses against Batch.cs.
"""
import argparse
import re
from pathlib import Path


def ok(b,msg):
    if not b: raise ValueError(msg)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--total',type=int,required=True)
    ap.add_argument('--full',action='store_true',help='require compiled-in full reflection census and mode=all')
    ap.add_argument('--batch',nargs='+',type=Path,help='Batch.cs result TSVs; ordered, replace budget with exhausted reruns')
    ap.add_argument('logs',nargs='+',type=Path)
    a=ap.parse_args(); refs={}
    for f in a.batch or []:
        for line in f.read_text().splitlines()[1:]:
            if not line:continue
            v=line.split('\t');refs[v[0]]=(v[1],int(v[2]),int(v[6]) if len(v)==8 else None)
    n=a.total;parts=len(a.logs);ids=set();ref_seen=set();cases=roots=tails=0
    if a.full:ok(n==6769011,'wrong full total')
    for p in a.logs:
        with p.open() as f:
            m=re.fullmatch(r'# three-v1 endpoint=0 shard=(\d+)/(\d+) mode=(.+)',next(f).rstrip());ok(m is not None,str(p))
            id,S,mode=m.groups();id,S=int(id),int(S);ok(0<=id<parts and S==parts and id not in ids,'duplicate/wrong shard');ids.add(id)
            if a.full:ok(mode=='all','not full mode')
            ok(next(f).rstrip()=='ordinal\ti\tj\tk\tstatus\troot_tens\tkey_quads\tcandidate_tails\tseconds','columns')
            done=0;footer=False;last=None
            for l in f:
                ok(not footer,'data after footer')
                if l.startswith('#'):
                    m=re.fullmatch(r'# COMPLETE seen=(\d+) done=(\d+) raw=(\d+) elapsed_s=(\S+)',l.rstrip());ok(m is not None,'incomplete/witness attempt')
                    ns,ds,raw=map(int,m.groups()[:3]);ok(ns==n and ds==done and (not a.full or raw==13538022),'footer counts');footer=True;continue
                v=l.rstrip().split('\t');ok(len(v)==9,'partial row');ordinal,i,j,k=map(int,v[:4]);t=(i,j,k);r,q,h=map(int,v[5:8]);ok(ordinal==id+done*parts and 0<=i<j<k<8214 and v[4]=='exhausted','uncovered ordinal or invalid case');ok(min(r,q,h)>=0 and float(v[8])>=0,'counter');
                if a.full:ok(last is None or last<t,'nonmonotonic case ids')
                if refs:
                    key='t3-%d-%d-%d'%t;ref=refs.get(key);ok(key not in ref_seen and ref is not None and ref[:2]==('exhausted',r) and ref[2] in (None,h),'Batch mismatch '+key);ref_seen.add(key)
                done+=1;roots+=r;tails+=h;last=t
            ok(footer and done==n//parts+int(id<n%parts),'unfinished shard');cases+=done
    ok(len(ids)==parts and cases==n and (not refs or set(refs)==ref_seen),'missing cases')
    print(f'PASS endPolicy=0, {parts} complete shard(s), {cases} exhausted cases, root rows sum={roots}, Sidon tail checks={tails}, Batch reference matches={len(ref_seen)}')


if __name__=='__main__': main()
