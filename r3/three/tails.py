"""Extract nonzero-tail cases; check all reported completions using only the definition.
'prepare' is per original shard, preserving source order. 'check' verifies one
shard replay and optionally compares an independent binary multiset. Never
combine partial source runs. 'merge' aggregates normalized masks and multiplicity.
"""
import argparse, collections, hashlib, itertools, json, mmap, os, re, struct
from contextlib import ExitStack
from pathlib import Path

R=struct.Struct('<III'+'QI'*5); assert R.size==72
ID=struct.Struct('<HHH'); M=struct.Struct('<QI'); F=(1<<82)-1
CAT_HASH='370fd3c479e8c335b486e4b8d6c6ec075549cf1a6e3f3c0ee5b5b7d17f699ad3'
def require(b,msg):
    if not b:raise ValueError(msg)
def bits(x):
    while x:
        y=x&-x;yield y.bit_length();x^=y

def cat(path):
    raw=path.read_bytes();require(hashlib.sha256(raw).hexdigest()==CAT_HASH,'unverified eleven catalog');return [l|(h<<64) for l,h in M.iter_unpack(raw)]

def journal(path):
    # Require all ordinal slots for the named shard; for mode=all force census.
    with path.open() as f:
        m=re.fullmatch(r'# three-v1 endpoint=0 shard=(\d+)/(\d+) mode=(.+)',next(f).rstrip());require(m,'bad journal')
        sh,ns,mode=int(m[1]),int(m[2]),m[3];require(ns>0 and 0<=sh<ns,'bad shard')
        require(next(f).strip()=='ordinal\ti\tj\tk\tstatus\troot_tens\tkey_quads\tcandidate_tails\tseconds','columns');count=0;footer=False
        for line in f:
            require(not footer,'trailing data')
            if line.startswith('#'):
                m=re.fullmatch(r'# COMPLETE seen=(\d+) done=(\d+) raw=(\d+) elapsed_s=(\S+)',line.strip());require(m,'not COMPLETE');n,d,raw=map(int,m.groups()[:3]);require(d==count==n//ns+(sh<n%ns),'incomplete shard');require(mode!='all' or (n,raw)==(6769011,13538022),'bad full census');footer=True;continue
            v=line.strip().split('\t');require(len(v)==9 and v[4]=='exhausted','nonexhausted source');o,i,j,k=map(int,v[:4]);r,q,h=map(int,v[5:8]);require(o==sh+count*ns and 0<=i<j<k<8214 and min(r,q,h)>=0,'bad ordinal or count');count+=1;yield o,(i,j,k),r,q,h
        require(footer,'incomplete source journal')

def prepare(a):
    c=cat(a.eleven);n=nn=nt=0
    # Fresh files only; an exception must not leave a publication-ready manifest.
    tmp=a.out.with_suffix(a.out.suffix+'.partial');require(not a.out.exists(),'existing manifest')
    with ExitStack() as ctx:
        om=None
        if a.ordmap:
            f=ctx.enter_context(a.ordmap.open('rb'));require(os.fstat(f.fileno()).st_size==6769011*6,'ordinal map size');om=ctx.enter_context(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ))
        out=ctx.enter_context(tmp.open('x',encoding='ascii',newline='\n'))
        for o,key,_,_,h in journal(a.source):
            if om is not None:require(ID.unpack_from(om,6*o)==key,'ordinal/triple discrepancy '+str(o))
            n+=1
            if h:
                groups='/'.join(','.join(map(str,bits(c[j]))) for j in key)
                out.write('t3-%d-%d-%d\t82\t11,11,11,10,10,10,10,9\t%s\t0\n'%(*key,groups));nt+=h;nn+=1
    tmp.rename(a.out);print(f'PASS source cases={n} nonzero={nn} tails={nt} independent_ordinals={om is not None}')

def canon(block):
    s=block.bit_length()-(block&-block).bit_length()+1
    b=block//(block&-block); reflected=sum(1<<(s-x) for x in bits(b));return min(b,reflected)

def records(f,key,count):
    seen=set()
    for z in range(count):
        raw=f.read(R.size);require(len(raw)==R.size,'short evidence');v=R.unpack(raw);require(v[:3]==key,'case mismatch')
        masks=[v[k]|(v[k+1]<<64) for k in range(3,13,2)];t=tuple(sorted(masks[:4]))+(masks[4],);require(t not in seen,'duplicated quartet in case');seen.add(t)
    return seen

def conflict(g):
    sums={};points=list(bits(g))
    for a,b in itertools.combinations_with_replacement(points,2):
        if a+b in sums:return (*sums[a+b],a,b)
        sums[a+b]=(a,b)
    return None

def gap_filter(mask):
    xs=list(bits(mask));total=0
    for t in range(1,9):
        total+=sum(xs[-t:])-sum(xs[:t]);m=9*t-t*(t+1)//2
        if total<m*(m+1)//2:return t
    return 0

def check(a):
    c=cat(a.eleven); nonzero=allcases=nt=aps=outside=0; unique=collections.Counter();sha=hashlib.sha256();gaps=collections.Counter();absolute=collections.Counter()
    normalized_out=a.normalized;require(not normalized_out.exists(),'existing normalized summary'); require(not a.summary.exists(),'existing summary');tmp=normalized_out.with_suffix(normalized_out.suffix+'.partial')
    with ExitStack() as ctx:
        b=ctx.enter_context(a.evidence.open('rb'));ref=ctx.enter_context(a.compare.open('rb')) if a.compare else None
        replay=iter(journal(a.replay))
        for _,key,root,patterns,h in journal(a.source):
            allcases+=1
            if not h:continue
            rr=next(replay,None);require(rr and rr[1:]==(key,root,patterns,h),'replay count mismatch: '+str(key));nonzero+=1
            occupied=0
            for i in key:
                g=c[i];require(not(g&occupied) and not conflict(g),'invalid triple');occupied|=g
            rows=records(b,key,h)
            if ref is not None:require(rows==records(ref,key,h),'independent multiset mismatch')
            for *ten,tail in sorted(rows):
                m=occupied
                for g in ten:
                    require(g.bit_count()==10 and not(g&m) and not conflict(g),'invalid ten');m|=g
                require(tail==F^m and tail.bit_count()==9,'bad complement');
                if conflict(tail) is None:raise ValueError('VALID WITNESS '+str([list(bits(c[i])) for i in key]+[list(bits(g)) for g in ten]+[list(bits(tail))]))
                # Dilations/translations/reflections preserve all pair-sum equalities.
                sh=canon(tail);unique[sh]+=1;absolute[tail]+=1;gaps[gap_filter(sh)]+=1;nt+=1;outside+=int(bool(tail&((1<<0)|(1<<81))))
                aps+=int(any(tail&(1<<(2*y-x-1)) for x,y in itertools.combinations(bits(tail),2) if 2*y-x<=82))
                sha.update(struct.pack('<III',*key));sha.update(b''.join(M.pack(g&((1<<64)-1),g>>64) for g in [*ten,tail]))
        require(next(replay,None) is None,'surplus replay case');require(not b.read(1) and (ref is None or not ref.read(1)),'surplus evidence');
    with tmp.open('x') as f:
        for sh,num in sorted(unique.items()):
            # Direct equal-sum witness on translation/reflection representative, 0-based coordinates.
            a1,b1,c1,d1=conflict(sh); f.write(f'{sh:x}\t{num}\t{a1-1},{b1-1},{c1-1},{d1-1}\n')
    tmp.rename(normalized_out)
    raw_digest=hashlib.sha256()
    if a.counts:require(not a.counts.exists(),'existing raw-multiplicity file')
    with ExitStack() as ctx:
        counts=ctx.enter_context(a.counts.open('xb')) if a.counts else None
        for mask,num in sorted(absolute.items()):
            row=struct.pack('<QIQ', mask&((1<<64)-1),mask>>64,num);raw_digest.update(row)
            if counts:counts.write(row)
    with a.source.open() as f:source_header=next(f).strip()
    out=dict(source=str(a.source),source_header=source_header,normalized_sha256=hashlib.sha256(normalized_out.read_bytes()).hexdigest(),cases=allcases,nonzero_cases=nonzero,tail_occurrences=nt,distinct_absolute_tails=len(absolute),absolute_multiplicity_sha256=raw_digest.hexdigest(),distinct_shapes=len(unique),tail_with_endpoint=outside,contains_three_term_AP=aps,gap_filter_first_t=dict(sorted(gaps.items())),independent_multisets=ref is not None,canonical_multiset_sha256=sha.hexdigest());a.summary.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))

def merge(a):
    classes=collections.Counter();occ=0
    for p in a.files:
        for l in p.read_text().splitlines():
            k,n,proof=l.split('\t');n=int(n);mask=int(k,16);x,y,u,v=map(int,proof.split(','));require(n>0 and canon(mask)==mask and 0<=x<=y and 0<=u<=v and x+y==u+v and (x,y)!=(u,v) and all(mask>>i&1 for i in (x,y,u,v)),'bad normalized conflict');classes[mask]+=n;occ+=n
    print(json.dumps(dict(files=len(a.files),occurrences=occ,distinct_normalized_shapes=len(classes),max_multiplicity=max(classes.values(),default=0))))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(required=True)
    z=sub.add_parser('prepare');z.add_argument('source',type=Path);z.add_argument('eleven',type=Path);z.add_argument('out',type=Path);z.add_argument('--ordmap',type=Path,help='independent full-mode ordinal map (not for sample-manifest ordinals)');z.set_defaults(fun=prepare)
    z=sub.add_parser('check');
    for name in ['source','replay','evidence','eleven','normalized','summary']:z.add_argument(name,type=Path)
    z.add_argument('--compare',type=Path,help='independent C# evidence, same source case order');z.add_argument('--counts',type=Path,help='sorted 20-byte (<QIQ) absolute 82-bit tail + multiplicity records');z.set_defaults(fun=check)
    z=sub.add_parser('merge');z.add_argument('files',nargs='+',type=Path);z.set_defaults(fun=merge)
    args=p.parse_args();args.fun(args)
