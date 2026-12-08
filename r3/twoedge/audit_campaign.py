"""Independent canonical-pair census and checkpoint audit. Python 3.9+. No third party dependencies."""
import argparse,csv,hashlib,json,re,struct,sys
from pathlib import Path
from functools import lru_cache
N=1142922

def require(ok,message):
    if not ok:raise ValueError(message)

def catalog(path):
    masks=[x|(y<<64) for x,y in struct.iter_unpack('<QI',path.read_bytes())];require(len(masks)==len(set(masks))==8214,'11 catalog size/duplicates');index={m:i for i,m in enumerate(masks)};flip=[];texts=[]
    for m in masks:
        p=[i+1 for i in range(82) if m>>i&1];require(m<1<<82 and len(p)==11 and len({a+b for j,a in enumerate(p) for b in p[j:]})==66,'bad 11 ruler');flip.append(index[int(f'{m:082b}'[::-1],2)]);texts.append(','.join(map(str,p)))
    return masks,flip,texts

def pairs(m,flip):
    for i,a in enumerate(m):
        for j in range(i+1,len(m)):
            if a&m[j]:continue
            ri,rj=sorted((flip[i],flip[j]));
            if (i,j)<=(ri,rj):yield i,j

def part_lines(parts):
    for part in parts:
        with part.open(encoding='utf-8-sig') as f:
            for row in f:yield row.rstrip('\r\n')

def strict_rows(path):
    # Missing final newline means a killed process may have left the final row torn.
    with path.open('rb') as f:
        header=f.readline().decode('utf-8-sig').rstrip('\r\n').split('\t');required=['case','status','roots','branches','nodes','leaves','scans','priced','seconds'];require(header==required,f'bad table header {path}')
        for raw in f:
            if not raw.endswith(b'\n'):continue
            cells=raw.decode().rstrip('\r\n').split('\t');require(len(cells)==len(header),f'bad result columns {path}');r=dict(zip(header,cells));require(r['status'] in ('budget','exhausted','witness'),f'bad status {path}')
            for k in required[2:-1]:require(r[k].isdecimal(),f'bad integer {k} {path}')
            require(0<=float(r['seconds'])<1e10,f'bad time {path}');yield r

def run():
    a=argparse.ArgumentParser();a.add_argument('catalog',type=Path);a.add_argument('campaign',type=Path);a.add_argument('--require-full',action='store_true');v=a.parse_args();m,flip,txt=catalog(v.catalog);parts=sorted(v.campaign.glob('part*.txt'));require(parts,'no manifest parts');lines=iter(part_lines(parts));n=0
    for i,j in pairs(m,flip):
        expected=f't2-{i}-{j}\t82\t11,11,10,10,10,10,10,10\t{txt[i]}/{txt[j]}\t0';require(next(lines,None)==expected,f'manifest differs at ordinal {n}');n+=1
    require(next(lines,None) is None and n==N,'incorrect manifest census');done_count=0;budgets=0;found=0;retries=0
    for part in parts:
        expected={s.split('\t',1)[0] for s in part.read_text(encoding='utf-8-sig').splitlines()};done=set();attempt_dir=part.parent/part.stem
        for result in sorted(attempt_dir.glob('run*.tsv')):
            match=re.fullmatch(r'run(\d+)\.tsv',result.name);require(match,'unexpected attempt filename');attempt_input=attempt_dir/f'in{match[1]}.txt';allowed={s.split('\t',1)[0] for s in attempt_input.read_text(encoding='utf-8-sig').splitlines()};require(allowed<=expected,'unrecognized attempt input');seen=set()
            for r in strict_rows(result):
                name=r['case'];require(name in allowed and name not in seen,'foreign/duplicate result row');seen.add(name)
                if r['status']=='exhausted':retries+=name in done;done.add(name)
                elif r['status']=='budget':budgets+=1
                else:found+=1
        done_count+=len(done)
    print(json.dumps({'canonical_cases':n,'exhausted_unique':done_count,'remaining':n-done_count,'budget_rows':budgets,'duplicate_exhausted_across_attempts':retries,'witness_rows_needing_verifier':found}));require(not v.require_full or (n==done_count and not found),'entire family is not exhausted')
if __name__=='__main__':run()
