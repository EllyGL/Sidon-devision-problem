"""Authenticated streaming global histogram merge for per-shard audited tail outputs.
Recheck normalized conflicts, multiplicities, canonical shape and SHA-256s.
Works on partial/sample sets too; only the caller's shard/ordinal audit proves coverage.
"""
import argparse,collections,hashlib,heapq,itertools,json,struct
from pathlib import Path
from tails import canon, require

S=struct.Struct('<QIQ')
def source(path,summary,kind):
    dig=hashlib.sha256();total=0;last=-1
    with path.open('rb') as f:
        if kind=='absolute':
            for raw in iter(lambda:f.read(S.size),b''):
                dig.update(raw);l,h,n=S.unpack(raw);k=l|(h<<64);require(k>last and n>0 and k.bit_length()<=82 and k.bit_count()==9,'invalid absolute record');total+=n;last=k;yield k,n
        else:
            for raw in f:
                dig.update(raw);a,n,w=raw.decode('ascii').strip().split('\t');k=int(a,16);n=int(n);x,y,u,v=map(int,w.split(','));require(k>last and n>0 and canon(k)==k and k.bit_count()==9 and 0<=x<=y and 0<=u<=v and x+y==u+v and (x,y)!=(u,v) and all(k>>i&1 for i in (x,y,u,v)), 'invalid direct collision');total+=n;last=k;yield k,n
    sha=summary['absolute_multiplicity_sha256' if kind=='absolute' else 'normalized_sha256'];require(total==summary['tail_occurrences'] and dig.hexdigest()==sha,'multiplicity or SHA mismatch')

def merge(paths):
    summaries=[json.loads((x/'check.json').read_text()) for x in paths];o={}
    for kind,fn in [('absolute','absolute-counts.bin'),('normalized','shapes.tsv')]:
        it=heapq.merge(*(source(p/fn,s,kind) for p,s in zip(paths,summaries)));d=hashlib.sha256();total=distinct=maximum=0;hist=collections.Counter()
        for mask,g in itertools.groupby(it,key=lambda row:row[0]):
            n=sum(c for k,c in g);d.update(S.pack(mask&((1<<64)-1),mask>>64,n));total+=n;distinct+=1;maximum=max(maximum,n);hist[n]+=1
        o[kind]=dict(occurrences=total,distinct=distinct,max_multiplicity=maximum,digest_sha256=d.hexdigest(),multiplicity_hist=dict(sorted(hist.items())))
    require(o['absolute']['occurrences']==o['normalized']['occurrences'],'total mismatch');return o

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dirs',nargs='+',type=Path);args=p.parse_args();print(json.dumps(merge(args.dirs),indent=2))
