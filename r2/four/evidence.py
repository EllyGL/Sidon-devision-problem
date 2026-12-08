"""Run after both complete replays in this directory. Checks residual MULTIPLICITIES and emits reproducible archives."""
from pathlib import Path
import hashlib, gzip, struct, collections, json, sys

def vals(path):
    return [l+(h<<64) for l,h in struct.iter_unpack('<QI',Path(path).read_bytes())]

def rev(x):return int(f'{x:082b}'[::-1],2)

def packed(xs):return b''.join(x.to_bytes(12,'little') for x in xs)

def archive(name,data):
    with open(name+'.gz','wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0) as g:g.write(data)
    return {'bytes':len(data),'sha256_raw':hashlib.sha256(data).hexdigest(),'gzip_bytes':Path(name+'.gz').stat().st_size}

def main():
    r=vals('r82.bin'); q=Path('all82.bin').read_bytes(); ledger=Path('full.ledger').read_bytes(); residual=vals('full.resid'); indep=collections.Counter(vals('ind.resid')); assert len(q)//16==len(ledger)//12==258227
    assert len(indep)>0 and sum(indep.values())==475748
    pos=0;expected=collections.Counter();ridx={v:i for i,v in enumerate(r)};mir=[ridx[rev(x)] for x in r];selfq=0
    for ids,(nt,np,ns) in zip(struct.iter_unpack('<4i',q),struct.iter_unpack('<3i',ledger)):
        refs=tuple(sorted(mir[i] for i in ids));assert ids<=refs;selfq+=ids==refs
        seg=residual[pos:pos+np];pos+=np;expected.update(seg)
        if ids!=refs:expected.update(map(rev,seg))
    assert pos==len(residual)==238298 and expected==indep and selfq==227
    out={'canonical_quads':258227,'self_mirror_quads':selfq,'canonical_pairs':pos,'all_pairs':sum(indep.values()),'distinct_18_residuals':len(indep),'primary_distinct':len(set(residual)),'exact_multisets_match':True,'archives':{}}
    for name,data in [('quads82',q),('ledger82',ledger),('residuals82',packed(sorted(indep))),('rulers82',packed(r))]:out['archives'][name]=archive(name,data)
    print(json.dumps(out,indent=2));Path('evidence.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
