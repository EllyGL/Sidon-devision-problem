"""Archive only committed cloud results, not live attempts, logins, or executables. Run in the allocated search directory."""
from pathlib import Path
import argparse,tarfile,json,time,hashlib,os
p=argparse.ArgumentParser();p.add_argument('prefix');a=p.parse_args();root=Path.cwd();capture=int(time.time());fl=[];gfl=[];t2=gpu=0
for st in sorted(Path('full-two').glob('part*/status.json')):
    s=json.loads(st.read_text());part=st.parent
    if s['done']!=s['total']:continue
    fl.append(Path('full-two')/(part.name+'.txt'));fl+=sorted(q for q in part.iterdir() if q.is_file() and q.suffix in {'.json','.tsv','.txt','.cert','.log'});t2+=s['done']
for f in sorted(Path('gpu-casechecks').glob('part*/complete.json')):
    s=json.loads(f.read_text());d=f.parent;gpu+=s['cases'];gfl += [d/n for n in ['complete.json','source.tsv','source.cert','verified.tsv','native.log'] if (d/n).is_file()]
def pack(dest,files):
    target=Path(a.prefix+'-'+dest+'.tgz');assert not target.exists();tmp=target.with_suffix('.part');
    with tarfile.open(tmp,'w:gz',compresslevel=2) as z:
        for f in files:z.add(f,arcname=f.as_posix(),recursive=False)
    os.replace(tmp,target);return {'asset':target.name,'files':len(files),'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
entries=[pack('two-completed',fl),pack('gpu-verified',gfl)];
if Path('full-three-sidecar/complete.json').exists():entries.append(pack('three-sidecar',[q for q in sorted(Path('full-three-sidecar').rglob('*')) if q.is_file()]))
meta={'snapshot_unix':capture,'two_exhausted_in_archive':t2,'gpu_verified_in_archive':gpu,'scope':'closed chunks only; later results remain on instance','files':entries};Path(a.prefix+'-inventory.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta))
