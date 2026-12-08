"""Publish a small reproducible platform snapshot. No login data, transient binaries, giant logs, or SSH paths."""
import hashlib,json,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
FIXED=['verify.py','sources/paper81.json','r2/four/Gen.cs','r2/global/Atlas.cs','r2/global/Batch.cs','r2/global/wide3.tsv','r2/global/wide3-results.tsv','r2/global/wide3-tail.tsv','r2/global/sample2.tsv','r2/global/sample3.tsv','r2/four/rulers82.gz','r3/epyc_report.py','r3/epyc-pilot.tgz','r3/epyc-tail-results.tsv','r3/epyc-tail.tsv','r3/status_remote.py','r3/epyc-progress.json','r3/README.md','r3/package_checkpoint.py']
ALLOWED={'.md','.py','.cpp','.cs','.cu','.sh','.tsv','.log','.txt','.jsonl','.json','.gz','.tgz'}

def main():
 files={p for p in FIXED if (R/p).is_file()}
 for folder in ['recover81','three','twoedge','gpu','packing']:
    for p in (R/'r3'/folder).rglob('*'):
        if not p.is_file() or p.suffix not in ALLOWED or p.stat().st_size>12_000_000 or '__pycache__' in p.parts or 'full-audit' in p.parts:continue
        files.add(p.relative_to(R).as_posix())
 out=R.parent/'sidon82-epyc-checkpoint.zip';meta=[]
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in sorted(files):
        b=(R/f).read_bytes();z.writestr('sidon82/'+f,b);meta.append(hashlib.sha256(b).hexdigest()+'  '+f)
    z.writestr('sidon82/SHA256SUMS','\n'.join(meta)+'\n')
 with zipfile.ZipFile(out) as z:
    if z.testzip() is not None:raise RuntimeError('archive CRC mismatch')
    for l in z.read('sidon82/SHA256SUMS').decode().splitlines():
        h,name=l.split('  ',1); assert hashlib.sha256(z.read('sidon82/'+name)).hexdigest()==h
 print(out.name,out.stat().st_size,len(files),'files',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':main()
