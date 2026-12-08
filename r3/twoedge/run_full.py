"""Resume an exhaustive 82/8 two-large-class campaign on one allocated Linux node.
Builds the ALL Atlas manifest once; disk-backed pieces have disjoint, contiguous case IDs.
Every retry uses fresh paths. Only a checked witness or an 'exhausted' record settles an ID.
"""
import argparse, concurrent.futures as cf, csv, hashlib, json, os, pathlib, shutil, subprocess, sys, time
from threading import Event
P=pathlib.Path

def emit(p, txt):
    tmp=p.with_name(p.name+'.tmp');tmp.write_text(txt,encoding='utf-8');os.replace(tmp,p)

def solve_chunk(part, exe, ten, timeout, passes, verify, done):
    if done.is_set():return
    task=part.parent/part.stem; task.mkdir(exist_ok=True); manifest=part.read_text().splitlines(); expected={s.split('\t')[0]:s for s in manifest}; assert len(manifest)==len(expected)
    completed={}; attempts=sorted(task.glob('*.tsv')); # only completed rows from previous attempts
    for p in attempts:
        if not p.name.startswith('run'):continue
        for r in csv.DictReader(p.open(),delimiter='\t'):
            if r.get('status')=='exhausted' and r.get('seconds') is not None:completed[r['case']]=r
    if set(completed)-set(expected):raise RuntimeError('foreign case in '+str(task))
    missing=[s for k,s in expected.items() if k not in completed]
    if not missing: return
    round_=len(attempts)+1; inp=task/f'in{round_}.txt';inp.write_text('\n'.join(missing)+'\n');out=task/f'run{round_}.tsv';wit=task/f'candidate{round_}.json';log=task/f'run{round_}.log';cert=task/f'run{round_}.cert';cmd=[exe,ten,str(inp),str(timeout),str(out),str(wit),str(passes),'1',str(cert),'2'];t=time.time()
    with log.open('w') as f:
        f.write(json.dumps({'command':cmd,'started':t})+'\n');f.flush();subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT);f.write(json.dumps({'ended':time.time()})+'\n')
    if wit.is_file():
        subprocess.run([sys.executable,verify,'--n','82',str(wit)],check=True);emit(part.parent/'VERIFIED-WITNESS.json',wit.read_text());done.set();return
    rs=list(csv.DictReader(out.open(),delimiter='\t')); assert {r['case'] for r in rs}=={s.split('\t')[0] for s in missing} and len(rs)==len(missing)
    for r in rs:
        if r['status']=='exhausted':completed[r['case']]=r
    emit(task/'status.json',json.dumps({'done':len(completed),'total':len(expected),'last_wall_s':time.time()-t,'attempt':round_}))

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=P,required=True);p.add_argument('--mode',choices=['prepare','run','audit'],required=True);p.add_argument('--atlas',default='sidon82/r2/global/Atlas.exe');p.add_argument('--ten',default='sidon82/r2/four/ten82.bin');p.add_argument('--eleven',default='sidon82/r2/four/r82.bin');p.add_argument('--exe',default='./price1');p.add_argument('--verify',default='sidon82/verify.py');p.add_argument('--workers',type=int,default=16);p.add_argument('--per-case',type=float,default=90);p.add_argument('--passes',type=int,default=5);p.add_argument('--chunk-size',type=int,default=4096);p.add_argument('--phase',type=int,default=0);p.add_argument('--phases',type=int,default=1);a=p.parse_args();r=a.root
    if not (1<=a.workers<=16 and a.per_case>0 and 0<=a.phase<a.phases):p.error('invalid limits')
    if a.mode=='prepare':
        r.mkdir(); full=r/'all.tsv';subprocess.run(['mono',a.atlas,'82',a.eleven,'2','1','0','0','826209',str(full)],check=True);count=0;buf=[]
        with full.open(encoding='utf-8-sig') as f:
            for l in f:
                buf.append(l);count+=1
                if len(buf)==a.chunk_size:(r/f'part{(count-1)//a.chunk_size:04d}.txt').write_text(''.join(buf));buf=[]
            if buf:(r/f'part{(count-1)//a.chunk_size:04d}.txt').write_text(''.join(buf))
        assert count==1142922;emit(r/'catalog.json',json.dumps({'cases':count,'chunk_size':a.chunk_size,'sha256':hashlib.sha256(full.read_bytes()).hexdigest()}));return
    if not (r/'catalog.json').is_file():raise RuntimeError('manifest preparation incomplete')
    parts=sorted(r.glob('part*.txt'))[a.phase::a.phases]
    if a.mode=='audit':
        ids=set();remaining=0
        for part in parts:
            expected={l.split('\t',1)[0] for l in part.read_text().splitlines()};assert not expected.intersection(ids);ids.update(expected);finished=set()
            for out in (r/part.stem).glob('run*.tsv'):
                for row in csv.DictReader(out.open(),delimiter='\t'):
                    if row.get('status')=='exhausted' and row.get('seconds') is not None:finished.add(row['case'])
            assert finished<=expected;remaining+=len(expected-finished)
        print(json.dumps({'expected':len(ids),'remaining':remaining,'exhausted':len(ids)-remaining}));return
    done=Event();start=time.time()
    with cf.ThreadPoolExecutor(a.workers) as pool:
        fs=[pool.submit(solve_chunk,part,a.exe,a.ten,a.per_case,a.passes,a.verify,done) for part in parts];
        for f in cf.as_completed(fs):f.result()
    print('sweep finished; audit before any conclusion; wall_s',time.time()-start)
if __name__=='__main__':main()
