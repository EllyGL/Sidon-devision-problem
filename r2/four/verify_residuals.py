"""Archive audit and a third, sum-bitset check; Python 3.9+, stdlib only."""
import argparse, gzip, hashlib, json, struct
from pathlib import Path
HERE=Path(__file__).resolve().parent

def can_split(mask):
    # Every inserted p produces sums p+a (a already marked) and p+p.
    seq=[i for i in range(82) if mask>>i&1]
    if len(seq)!=18:raise ValueError('wrong cardinality')
    # Assign extremes alternately, not in discovery order.
    seq=[seq[j] for k in range(9) for j in (k,17-k)]
    def dfs(i,marks,sums,size,other,other_sums,other_size):
        if i==18:return True
        p=seq[i];bit=1<<p
        new=(marks|bit)<<p
        if size<9 and not(new&sums) and dfs(i+1,marks|bit,sums|new,size+1,other,other_sums,other_size):return True
        new=(other|bit)<<p
        return i!=0 and other_size<9 and not(new&other_sums) and dfs(i+1,marks,sums,size,other|bit,other_sums|new,other_size+1)
    return dfs(0,0,0,0,0,0,0)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stride',type=int,default=499,help='check every Nth residual; 1 checks all');args=parser.parse_args();assert args.stride>0
    meta=json.loads((HERE/'evidence.json').read_text()); blobs={}
    for k,v in meta['archives'].items():
        raw=gzip.decompress((HERE/(k+'.gz')).read_bytes());assert len(raw)==v['bytes'] and hashlib.sha256(raw).hexdigest()==v['sha256_raw'];blobs[k]=raw
    rulers=[l+(h<<64) for l,h in struct.iter_unpack('<QI',blobs['rulers82'])];assert len(set(rulers))==8214
    for mask in rulers:
        p=[i for i in range(82) if mask>>i&1];assert len(p)==11 and len({a+b for j,a in enumerate(p) for b in p[j:]})==66
    ledger=list(struct.iter_unpack('<3i',blobs['ledger82']));assert tuple(map(sum,zip(*ledger)))==(7537732,238298,104865)
    assert len(ledger)==len(blobs['quads82'])//16==258227
    for ids in struct.iter_unpack('<4i',blobs['quads82']):
        assert ids[0]<ids[1]<ids[2]<ids[3];a,b,c,d=map(rulers.__getitem__,ids);assert not((a&b)|(a&c)|(a&d)|(b&c)|(b&d)|(c&d))
    prev=-1;tested=0
    for i,(l,h) in enumerate(struct.iter_unpack('<QI',blobs['residuals82'])):
        mask=l+(h<<64);assert mask>prev and mask<1<<82;prev=mask
        if not i%args.stride:assert not can_split(mask);tested+=1
    assert i+1==475520
    # Positive control: two disjoint nine-mark subsets of catalog rulers.
    p=[i for i in range(82) if rulers[0]>>i&1][:9];a=sum(1<<j for j in p);b=next(sum(1<<j for j in [i for i in range(82) if m>>i&1][:9]) for m in rulers if not(m&a));assert can_split(a|b)
    print(f'archives, rulers, ledger, quads OK; independent third sum checker: {tested}/475520 residuals, 0 completions; positive control OK')
if __name__=='__main__':main()
