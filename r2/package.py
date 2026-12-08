"""Build the AutoDL pilot and full second-round bundle. No executables, unpublished papers or generated large catalogs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse, hashlib

ROOT=Path(__file__).resolve().parents[1]
PILOT=('verify.py','r2/four/Gen.cs','r2/global/Atlas.cs','r2/global/Batch.cs','r2/global/pilot.py','r2/global/autodl.sh','r2/global/AUTODL.md')


def make_bundle(name, files):
    output=ROOT.parent/name
    with ZipFile(output,'w',ZIP_DEFLATED,compresslevel=6) as z:
        hashes=[]
        for rel in sorted(files):
            blob=(ROOT/rel).read_bytes(); z.writestr('sidon82/'+rel,blob);hashes.append(hashlib.sha256(blob).hexdigest()+'  '+rel)
        z.writestr('sidon82/SHA256SUMS', '\n'.join(hashes)+'\n')
    with ZipFile(output) as z:
        if z.testzip() is not None:raise ValueError('bad ZIP CRC')
        for row in z.read('sidon82/SHA256SUMS').decode().splitlines():
            digest,path=row.split('  ',1)
            if digest!=hashlib.sha256(z.read('sidon82/'+path)).hexdigest():raise ValueError(path)
    print(name,output.stat().st_size,hashlib.sha256(output.read_bytes()).hexdigest())


def include(rel):
    p=Path(rel); pieces=p.parts
    if any(x in pieces for x in ('__pycache__','upstream','src','dl','.git','.vendor','obj','bin')):return False
    if p.suffix.lower() not in {'.py','.cs','.json','.cnf','.drat','.gz','.tsv','.txt','.log','.sh','.md','.ps1','.slurm'}:return False
    return True


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--pilot-only',action='store_true');args=ap.parse_args();make_bundle('sidon82-autodl.zip',PILOT)
    if not args.pilot_only:make_bundle('sidon82-round2.zip',[p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and include(p.relative_to(ROOT).as_posix())])
