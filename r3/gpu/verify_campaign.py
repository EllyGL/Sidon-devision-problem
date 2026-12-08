"""Independently replay a full-two campaign's cuts as completed manifests become available.
Run from a campaign working directory; resource cap is on concurrent GPU auditors.
A failed check stops the pool rather than converting an error into an UNSAT conclusion.
"""
import argparse, concurrent.futures as cf, json, os, pathlib, subprocess, sys, time
P=pathlib.Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=3);p.add_argument('--expected',type=int,default=1142922);args=p.parse_args();assert 1<=args.workers<=4
    root=P('full-two');out=P('gpu-casechecks');out.mkdir(exist_ok=True); parts=sorted(root.glob('part*.txt'));results={};pending={};failed={};start=time.monotonic()
    def verification(part):
        dest=out/part.stem; log=out/(part.stem+'.log'); certificate=dest/'complete.json'
        if not certificate.exists():
            cmd=[sys.executable,'gpustream/audit_chunk.py','--exe','stream-build/streamcheck','--ten','sidon82/r2/four/ten82.bin','--manifest',str(part),'--out',str(dest)]
            with log.open('a') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
        summary=json.loads(certificate.read_text());expect=sum(1 for line in part.open() if line.strip() and not line.startswith('#'));assert summary['cases']==expect
        return (expect,summary['leaves'],summary['cuts'])
    def ready(part):
        st=root/part.stem/'status.json'
        if not st.exists():return False
        obj=json.loads(st.read_text());return obj['total']>0 and obj['done']==obj['total']
    with cf.ThreadPoolExecutor(args.workers) as exe:
        while len(results)<len(parts):
            if (root/'VERIFIED-WITNESS.json').exists():print('candidate in production; stop extras');return
            for fut in list(pending):
                if fut.done():
                    f=pending.pop(fut)
                    try:results[f]=fut.result()
                    except Exception as e:failed[f.stem]=str(e)
            s={'verified_cases':sum(v[0] for v in results.values()),'verified_chunks':len(results),'total_cases':args.expected,'leaves':sum(v[1] for v in results.values()),'cuts':sum(v[2] for v in results.values()),'errors':failed,'wall_s':time.monotonic()-start};tmp=out/'summary.tmp';tmp.write_text(json.dumps(s));os.replace(tmp,out/'summary.json')
            if failed:raise RuntimeError('Verifier failures: '+repr(failed))
            if len(results)==len(parts):break
            launched=0
            for part in parts:
                if len(pending)>=args.workers:break
                if part not in results and part not in pending.values() and ready(part):pending[exe.submit(verification,part)]=part;launched+=1
            if not launched:time.sleep(4 if pending else 12)
    assert sum(v[0] for v in results.values())==args.expected
    (out/'FULLY_VERIFIED').write_text(json.dumps({'cases':args.expected,'chunks':len(parts)}));print('independent T2 coverage and cut replay completed',flush=True)
if __name__=='__main__':main()
