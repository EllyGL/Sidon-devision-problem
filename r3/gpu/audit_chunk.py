"""Restartable, read-only audit of every completed case in ONE full-two chunk.
SQLite commits one case only after CPU prefix and all GPU leaves pass. No leaf files.
Snapshots the selected cut blocks and original manifest; keeps independent CPU sample.
One writer per output directory. Commands accept pathlib paths, no shell interpolation.
"""
import argparse,csv,hashlib,json,os,re,sqlite3,struct,subprocess,sys,time
from pathlib import Path


def ck(x,msg):
 if not x:raise ValueError(msg)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for d in iter(lambda:f.read(2<<20),b''):h.update(d)
 return h.hexdigest()
def select(parent,lines):
 selected={};prefix=b'T2CUT001'
 for path in sorted(parent.glob('run*.cert')):
  ledger=path.with_suffix('.tsv');ck(ledger.is_file(),'missing TSV '+str(path))
  with ledger.open() as l:valid={r['case'] for r in csv.DictReader(l,delimiter='\t') if r['status']=='exhausted'}
  with path.open('rb') as f:
   ck(f.read(8)==prefix,'bad proof magic');seen=set()
   while True:
    b=f.read(4)
    if not b:break
    ck(len(b)==4,'truncated block length');n,=struct.unpack('<I',b);ck(0<n<256,'bad name length');name=f.read(n).decode();z=f.read(8);depth,rec=struct.unpack('<II',z);ck(depth==2 and 0<rec<10000000 and name in valid and name in lines and name not in seen,'bad or unmatched certificate block '+name);seen.add(name);payload=f.read(40*rec);ck(len(payload)==40*rec,'truncated certificate');block=b+name.encode()+z+payload
    selected.setdefault(name,block) # choose first exhausted proof if genuine retries overlap
   ck(seen==valid,'not a closed attempt: incomplete proof/ledger match')
 ck(lines.keys()==selected.keys(),'chunk unfinished or missing cuts: '+str(len(lines.keys()-selected.keys())));return selected

def bundle(out,names,lines,blocks,tag):
 m=out/(tag+'.tsv');c=out/(tag+'.cert')
 with m.open('wb') as f, c.open('wb') as g:
  g.write(b'T2CUT001')
  for k in names:f.write(lines[k]+b'\n');g.write(blocks[k])
 return m,c

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for k in ['exe','ten','manifest','out']:ap.add_argument('--'+k,type=Path,required=True)
 ap.add_argument('--attempt-dir',type=Path);ap.add_argument('--cpu-checker',type=Path);ap.add_argument('--cpu-sample',type=int,default=0,help='independent CPU spot-check; 0 disables')
 ap.add_argument('--cpu-timeout',type=float,default=120,help='seconds; timeout marks CPU comparison incomplete, not GPU failure');a=ap.parse_args()
 ck(a.cpu_sample>=0 and (not a.cpu_sample or a.cpu_checker),'CPU sampling requires --cpu-checker');a.out.mkdir(exist_ok=True);a.exe=a.exe.resolve();parent=a.attempt_dir or a.manifest.with_suffix('');lines={};start=time.monotonic();out=a.out
 for row in a.manifest.read_bytes().decode('utf-8-sig').splitlines():
  name=row.split('\t')[0];ck(re.fullmatch(r't2-\d+-\d+',name) and name not in lines,'bad manifest');lines[name]=row.encode()
 ck(lines,'empty manifest');blocks=select(parent,lines);dur_load=time.monotonic()-start
 provenance={'format':1,'checker_sha256':sha(a.exe),'catalog_sha256':sha(a.ten),'manifest_sha256':sha(a.manifest),'selected_blocks_sha256':hashlib.sha256(b''.join(blocks[k] for k in lines)).hexdigest()};ck(provenance['catalog_sha256']=='06932c15084de55761e0f46a930f011f7c49c1ea2d4264b07a70b18541794afa','unverified ten catalogue')
 lock=out/'campaign.json'
 if lock.exists():ck(json.loads(lock.read_text())==provenance,'refusing incompatible resume')
 else:
  with lock.open('x') as f:json.dump(provenance,f,indent=2)
  bundle(out,lines,lines,blocks,'source')
 # This file is itself a reusable standalone CPU-checkable certificate bundle.
 ck(sha(out/'source.cert')==hashlib.sha256(b'T2CUT001'+b''.join(blocks[k] for k in lines)).hexdigest(),'archived certificate mismatch')
 db=sqlite3.connect(out/'cases.sqlite');db.execute('PRAGMA synchronous=FULL');db.execute('CREATE TABLE IF NOT EXISTS ok(id TEXT PRIMARY KEY,cuts INTEGER,leaves INTEGER,rows INTEGER,tasks INTEGER,batches INTEGER,fallback INTEGER,kernel REAL,seconds REAL)');db.commit();done={r[0] for r in db.execute('SELECT id FROM ok')};ck(done<=lines.keys(),'foreign checkpoint');pending=[n for n in lines if n not in done]
 if pending:
  m,c=bundle(out,pending,lines,blocks,'remaining');cmd=[str(a.exe),str(a.ten),str(m),str(c),'--full-manifest'];print('RUN',json.dumps(cmd),'restart_skip',len(done),flush=True);seen=set()
  with (out/'native.log').open('a') as log,subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log,text=True,bufsize=1) as proc:
   try:
    for l in proc.stdout:
     log.write(l);log.flush()
     if not l.startswith('CASE_OK\t'):continue
     v=l.strip().split('\t');ck(len(v)==10 and v[1] in blocks and v[1] in pending and v[1] not in seen,'unexpected completion');vals=list(map(int,v[2:8]))+list(map(float,v[8:10]));ck(all(x>=0 for x in vals),'bad counters');db.execute('INSERT INTO ok VALUES(?,?,?,?,?,?,?,?,?)',[v[1],*vals]);db.commit();seen.add(v[1]);
    ret=proc.wait();ck(ret==0 and seen==set(pending),'native failure or missing cases; resume unsolved cases')
   except BaseException:
    proc.kill();proc.wait();raise
 records=list(db.execute('SELECT * FROM ok ORDER BY id'));ck(len(records)==len(lines),'incomplete');elapsed=time.monotonic()-start;ledger=out/'verified.tsv'
 with ledger.open('w',newline='') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(['case','cuts','leaves','mask_occurrences','first_tasks','batches','global_fallback_tasks','kernel_s','case_s']);w.writerows(records)
 sums=[sum(r[i] for r in records) for i in range(1,9)];byname={r[0]:r for r in records};summary=dict(provenance,cases=len(records),resumed_skipped=len(done),newly_verified=len(pending),archive_bytes=(out/'source.cert').stat().st_size,source_read_s=dur_load,driver_wall_before_cpu_s=elapsed,cuts=sums[0],leaves=sums[1],mask_occurrences=sums[2],first_tasks=sums[3],batches=sums[4],global_fallback_tasks=sums[5],kernel_s=sums[6],sum_case_wall_s=sums[7],frontier_disk_bytes=0)
 if a.cpu_sample:
  names=sorted(lines,key=lambda s:hashlib.sha256(('gpu-v1\0'+s).encode()).digest())[:a.cpu_sample];m,c=bundle(out,names,lines,blocks,'cpu-sample');t=time.monotonic();cmd=[str(a.cpu_checker.resolve()),str(a.ten),str(m),str(c),'--full-manifest'];sample=dict(ids=names,checker_sha256=sha(a.cpu_checker),gpu_case_s=sum(byname[x][8] for x in names))
  with (out/'cpu.log').open('w') as o:
   try:subprocess.run(cmd,stdout=o,stderr=subprocess.STDOUT,check=True,timeout=a.cpu_timeout);sample['status']='PASS'
   except subprocess.TimeoutExpired:sample['status']='INCOMPLETE_TIMEOUT'
  sample['full_cpu_s']=time.monotonic()-t;summary['cpu_comparison']=sample
 (out/'complete.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary));db.close()

if __name__=='__main__':main()
