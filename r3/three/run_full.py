"""Run fixed non-overlapping t=3 shards on the allocated host and watch for a checked witness."""
import argparse,concurrent.futures,json,os,pathlib,subprocess,sys,time

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',required=True);p.add_argument('--ten',required=True);p.add_argument('--eleven',required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--workers',type=int,default=16);p.add_argument('--shards',type=int,default=64);p.add_argument('--after81',type=pathlib.Path);p.add_argument('--verify',type=pathlib.Path,required=True);a=p.parse_args()
    assert 1<=a.workers<=16 and a.shards>=a.workers;a.out.mkdir()
    def queue(slot):
        if a.after81:
            ready=a.after81/f'{slot}.log'
            wait_start=time.monotonic()
            while not ready.exists() or '\ncomplete ' not in ready.read_text(errors='replace'):
                if time.monotonic()-wait_start>1800:raise TimeoutError('missing recovery completion '+str(ready))
                time.sleep(2)
        for shard in range(slot,a.shards,a.workers):
            if (a.out/'VERIFIED-WITNESS.json').exists():break
            log=a.out/f'{shard}.tsv';wit=a.out/f'{shard}.json';cmd=[a.exe,a.ten,a.eleven,'all',str(shard),str(a.shards),str(log),str(wit)]
            with (a.out/f'{shard}.log').open('w') as f:
                start=time.time();f.write(json.dumps({'start':start,'command':cmd})+'\n');f.flush();subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True);f.write(json.dumps({'end':time.time()})+'\n')
            if wit.exists():
                subprocess.run([sys.executable,str(a.verify),'--n','82',str(wit)],check=True); (a.out/'VERIFIED-WITNESS.json').write_bytes(wit.read_bytes());break
    with concurrent.futures.ThreadPoolExecutor(a.workers) as ex: list(ex.map(queue,range(a.workers)))
    print('all assigned queues returned',flush=True)
if __name__=='__main__':main()
