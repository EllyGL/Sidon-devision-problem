"""Independent all-ordinal replay: compare all primary vs independent roots and tail counts, including zero-tail cases."""
import argparse,concurrent.futures as cf,csv,hashlib,itertools,json,os,pathlib,subprocess,sys,time
P=pathlib.Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=6);p.add_argument('--out',type=P,default=P('independent-three-full'));a=p.parse_args();o=a.out;o.mkdir(exist_ok=True); assert 1<=a.workers<=16
    def data(p):
        with p.open() as f:
            for line in f:
                if line[:1].isdigit():yield line.rstrip('\r\n').split('\t')
    def do(i):
        chk=o/f'{i}.json'; log=o/f'{i}.tsv'; primary=P('full-three')/f'{i}.tsv';w=o/f'witness{i}.json'
        if not chk.exists():
            with (o/f'launch{i}.log').open('w') as f:subprocess.run(['./independent-three','map','independent-three.index','sidon82/r2/four/r82.bin','three-proof/ordinals.bin',str(i),'6769011','64',str(log),str(w)],stdout=f,stderr=subprocess.STDOUT,check=True)
            n=ten=tails=valid=0
            for l,r in itertools.zip_longest(data(primary),data(log)):
                if l is None or r is None or l[:4]!=r[:4] or int(l[0])!=i+64*n or l[4]!='exhausted' or r[4]!='exhausted' or l[5]!=r[5] or l[7]!=r[8] or r[9]!='0':raise ValueError((i,n,l,r))
                n+=1;ten+=int(r[5]);tails+=int(r[8]);valid+=int(r[9]);
            if n!=len(range(i,6769011,64)):raise ValueError('incomplete shard')
            st={'records':n,'root_tens':ten,'tails':tails,'valid':valid,'sha256_independent':hashlib.sha256(log.read_bytes()).hexdigest(),'sha256_primary':hashlib.sha256(primary.read_bytes()).hexdigest()};chk.write_text(json.dumps(st))
        return json.loads(chk.read_text())
    start=time.monotonic();
    with cf.ThreadPoolExecutor(a.workers) as ex:records=list(ex.map(do,range(64)))
    total={k:sum(r[k] for r in records) for k in ['records','root_tens','tails','valid']};assert total==dict(records=6769011,root_tens=30075449689,tails=1357176,valid=0);total['wall_s']=time.monotonic()-start;total['shards']=records;(o/'complete.json').write_text(json.dumps(total,indent=2));print({k:v for k,v in total.items() if k!='shards'})
if __name__=='__main__':main()
