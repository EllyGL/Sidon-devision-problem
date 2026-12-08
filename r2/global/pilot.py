"""Run a short CPU-only pilot inside an already allocated node. No SSH or submission."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]


def memory_mib():
    if os.name=='nt':
        import ctypes as ct
        class Mem(ct.Structure):
            _fields_=[('size',ct.c_uint32),('load',ct.c_uint32)]+[(key,ct.c_uint64) for key in ('total','avail','p1','p2','p3','p4','p5')]
        m=Mem();m.size=ct.sizeof(m)
        if not ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(m)):raise OSError('GlobalMemoryStatusEx failed')
        return m.avail//(1<<20)
    info=Path('/proc/meminfo').read_text(); available=int(next(l for l in info.splitlines() if l.startswith('MemAvailable:')).split()[1])//1024
    for parent in [Path('/sys/fs/cgroup'),Path('/sys/fs/cgroup/memory')]:
        for cap,usage in [('memory.max','memory.current'),('memory.limit_in_bytes','memory.usage_in_bytes')]:
            try:available=min(available,(int((parent/cap).read_text())-int((parent/usage).read_text()))//(1<<20))
            except (OSError,ValueError):pass
    return available


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--workers',type=int,required=True);p.add_argument('--seconds',type=int,required=True,help='total wall limit, including startup');p.add_argument('--ram-mib',type=int,required=True,help='authorized RAM for the job; also limited by detected available RAM');p.add_argument('--out',type=Path,required=True);p.add_argument('--type',type=int,choices=[2,3],default=3);p.add_argument('--samples',type=int,default=128,help='cases per worker');p.add_argument('--nodes',type=int,default=2000000);p.add_argument('--seed',type=int,default=826209);p.add_argument('--parts',type=int,default=1024);p.add_argument('--first-part',type=int,default=0);p.add_argument('--mono',default='mono');a=p.parse_args()
    if not (1<=a.workers<=16 and 5<=a.seconds<=1800 and 1<=a.samples<=4096 and a.nodes>0 and 0<a.seed<2**32 and a.parts>0 and a.first_part>=0):p.error('invalid budget or shard selection')
    cat=ROOT/'r2/four/ten82.bin';catalog11=ROOT/'r2/four/r82.bin'; base=Path(__file__).resolve().parent
    for path,expected in [(cat,206994960),(catalog11,98568)]:
        if not path.is_file() or path.stat().st_size!=expected:p.error(f'build catalogs first: {path.name}')
    exe_prefix=[] if os.name=='nt' else [shutil.which(a.mono) or a.mono]; progs=[base/'Atlas.exe',base/'Batch.exe'];
    if not all(x.is_file() for x in progs):p.error('compile Atlas and Batch first')
    cpus=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count() or 1
    if 'SLURM_CPUS_PER_TASK' in os.environ:cpus=min(cpus,int(os.environ['SLURM_CPUS_PER_TASK']))
    ram=min(memory_mib(),a.ram_mib); w=min(a.workers,cpus,(ram-512)//1024,a.parts-a.first_part)
    if w<1:p.error('need an available shard, CPU and at least 1536 MiB RAM')
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);st=time.monotonic();end=st+a.seconds
    def worker(idx):
        folder=out/str(idx); folder.mkdir();cases=folder/'cases.tsv';results=folder/'results.tsv';wit=folder/'witness.json'
        history=[]
        for name,path,args in [('manifest',progs[0],[82,catalog11,a.type,a.parts,idx,a.samples,a.seed,cases]),('search',progs[1],None)]:
            left=end-time.monotonic()
            if left<1: return {'shard':idx,'status':'wall_limit','commands':history}
            if args is None: args=[82,cat,cases,results,wit,max(1,int(left)-1),a.nodes]
            cmd=[*exe_prefix,str(path),*map(str,args)];history.append(cmd)
            with (folder/(name+'.log')).open('wb') as f:
                try: subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=left)
                except subprocess.TimeoutExpired:return {'shard':idx,'status':'wall_limit','commands':history}
        if wit.is_file():
            with (folder/'verified.json').open('wb') as f:subprocess.run([sys.executable,str(ROOT/'verify.py'),'--n','82',str(wit)],stdout=f,check=True)
            status='verified_witness'
        else:status='read_per_case_ledger'
        return {'shard':idx,'status':status,'commands':history}
    summary={'type':a.type,'workers_requested':a.workers,'workers_used':w,'authorized_ram_mib':a.ram_mib,'effective_ram_mib':ram,'wall_limit_s':a.seconds,'args':sys.argv,'jobs':[]}
    print('pilot workers =',w,'memory limit =',ram,'MiB',flush=True)
    with ThreadPoolExecutor(max_workers=w) as threads:
        for fut in as_completed([threads.submit(worker,i) for i in range(a.first_part,a.first_part+w)]):
            try:summary['jobs'].append(fut.result())
            except Exception as ex:summary['jobs'].append({'status':'runner_error','error':str(ex)})
    summary['wall_s']=time.monotonic()-st; (out/'summary.json').write_text(json.dumps(summary,indent=2)); print('logs:',out)
    return int(any(r['status']=='runner_error' for r in summary['jobs']))
if __name__=='__main__':sys.exit(main())
