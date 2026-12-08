"""Push only a current research status snapshot to the repository's cloud-progress branch.
Run on the allocated host with an authorized repository-specific SSH identity in GIT_SSH_COMMAND.
Never reads or transfers SSH keys. Does not mark tasks done or change compute processes.
"""
import argparse,datetime,json,os,pathlib,subprocess,sys,time,traceback
P=pathlib.Path
REMOTE='git@github.com:EllyGL/Sidon-devision-problem.git'

def git(cwd,*args):return subprocess.run(['git',*args],cwd=cwd,text=True,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def main():
    a=argparse.ArgumentParser();a.add_argument('--root',type=P,required=True);a.add_argument('--checkout',type=P,required=True);a.add_argument('--interval',type=int,default=900);a.add_argument('--once',action='store_true');v=a.parse_args();base=v.root.resolve();q=v.checkout.resolve();assert v.interval>=300
    if not (q/'.git').exists():
        subprocess.run(['git','clone','--no-tags','--single-branch','--depth','1','-b','main',REMOTE,str(q)],check=True);git(q,'config','user.name','Sidon 82 cloud reporter');git(q,'config','user.email','sidon82-cloud@users.noreply.github.com');exists=git(q,'ls-remote','--heads','origin','cloud-progress').stdout.strip()
        if exists:git(q,'fetch','--depth','1','origin','cloud-progress');git(q,'checkout','-B','cloud-progress','FETCH_HEAD')
        else:git(q,'checkout','-b','cloud-progress')
    if git(q,'branch','--show-current').stdout.strip()!='cloud-progress':raise ValueError('incorrect snapshot checkout or branch')
    def sync():
        z=subprocess.run([sys.executable,str(base/'status_remote.py'),'--root',str(base)],capture_output=True,text=True,check=True);snapshot=json.loads(z.stdout);g=base/'gpu-casechecks'/'summary.json';w=base/'full-two'/'VERIFIED-WITNESS.json';f=base/'full-two'/'final-ledger-audit.json';t=base/'full-three-sidecar'/'complete.json';now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S');d={'captured_utc':now,'search':snapshot,'gpu':json.loads(g.read_text()) if g.is_file() else {},'witness_present':w.is_file(),'strict_audit_present':f.is_file() and f.stat().st_size>0,'all_gpu_verified':(base/'gpu-casechecks'/'FULLY_VERIFIED').is_file(),'three_sidecar_complete':t.is_file(),'claim':'Telemetry only; neither an unanalyzed candidate nor a partial negative is a global conclusion.'};(q/'status.json').write_text(json.dumps(d,indent=2)+'\n');git(q,'add','--','status.json');git(q,'commit','-m','Cloud counters: '+now+' UTC');git(q,'push','origin','HEAD:refs/heads/cloud-progress');print('pushed',now,snapshot['t2_exhausted_unique'],d['gpu'].get('verified_cases'),flush=True);return d
    failures=0
    while True:
        try:
            d=sync();failures=0
            if v.once or d['witness_present'] or (d['strict_audit_present'] and d['all_gpu_verified']):return
        except Exception:
            traceback.print_exc();failures+=1
            if v.once or failures>=8:raise
        time.sleep(v.interval)
if __name__=='__main__':main()
