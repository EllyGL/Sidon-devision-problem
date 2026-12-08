"""Local-to-the-allocated-host second pass, to be launched ONLY after primary search.
For each source shard perform ordinal check, replay only nonzero candidates,
independently validate quarters/tails, and retain all records + per-shard manifests.
Whole-source coverage is checked before any dry exclusion conclusion.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse,hashlib,json,re,subprocess,sys
import tails
from merge_evidence import merge

HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('exe','ten','eleven','ordmap','logs','out'):p.add_argument('--'+n,required=True,type=Path)
 p.add_argument('--shards',type=int,required=True);p.add_argument('--workers',type=int,required=True);a=p.parse_args()
 if not 1<=a.workers<=min(16,a.shards):p.error('invalid worker budget')
 ordhash=hashlib.sha256(a.ordmap.read_bytes()).hexdigest();tails.require(ordhash=='644728e54ba5150bfae977a09c849e656c6ce68115c24bdd4f0a76435bbf48c2','unverified order map');a.out.mkdir()
 logs=[a.logs/f'{i}.tsv' for i in range(a.shards)]
 subprocess.run([sys.executable,str(HERE/'audit.py'),'--full','--total','6769011',*map(str,logs)],check=True)
 def run(i):
    src=logs[i];out=a.out/f'{i}';out.mkdir();ta=HERE/'tails.py'
    with src.open() as f:tails.require(next(f).strip()==f'# three-v1 endpoint=0 shard={i}/{a.shards} mode=all','shard filename/header mismatch')
    mf=out/'nonzero.tsv';rj=out/'replay.tsv';eb=out/'evidence.bin';sm=out/'check.json';hn=out/'shapes.tsv';hm=out/'absolute-counts.bin'
    cmds=[[sys.executable,str(ta),'prepare',src,a.eleven,mf,'--ordmap',a.ordmap],
          [a.exe.resolve(),a.ten,a.eleven,mf,'0','1',rj,out/'witness.json',eb],
          [sys.executable,str(ta),'check',src,rj,eb,a.eleven,hn,sm,'--counts',hm]]
    with (out/'driver.log').open('x') as fp:
        for cmd in cmds:
            fp.write(json.dumps(list(map(str,cmd)))+'\n');fp.flush();subprocess.run(list(map(str,cmd)),stdout=fp,stderr=subprocess.STDOUT,check=True)
    return json.loads(sm.read_text())
 with ThreadPoolExecutor(a.workers) as ex:sm=list(ex.map(run,range(a.shards)))
 # The per-shard 20-byte tables and shape TSVs allow external sort for global
 # uniqueness counts without merging millions of uncompressed text records.
 cases=sum(s['cases'] for s in sm);tails.require(cases==6769011,'wrong ordinal coverage');gaps={str(t):sum(s['gap_filter_first_t'].get(str(t),0) for s in sm) for t in range(9)}
 total=dict(shards=a.shards,cases=cases,ordinal_map_sha256=ordhash,tail_occurrences=sum(s['tail_occurrences'] for s in sm),nonzero_cases=sum(s['nonzero_cases'] for s in sm),gap_filter_first_t=gaps,contains_three_term_AP=sum(s['contains_three_term_AP'] for s in sm),with_endpoint=sum(s['tail_with_endpoint'] for s in sm),shard_checks=sm)
 total['multiplicities']=merge([a.out/str(i) for i in range(a.shards)])
 (a.out/'complete.json').write_text(json.dumps(total,indent=2)+'\n');print(json.dumps({k:v for k,v in total.items() if k!='shard_checks'}))

if __name__=='__main__':main()
