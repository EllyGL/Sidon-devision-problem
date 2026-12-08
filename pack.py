"""Bundle just the self-contained project, excluding bytecode and local native builds."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib

ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    out=ROOT.parent/'sidon82-round1.zip'
    with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=6) as z:
        checks=[]
        for p in sorted(ROOT.rglob('*')):
            rel=p.relative_to(ROOT)
            if not p.is_file() or '__pycache__' in rel.parts or p.suffix.lower() in {'.exe','.dll','.pyc'}: continue
            content=p.read_bytes(); checks.append(hashlib.sha256(content).hexdigest()+'  '+rel.as_posix()); z.writestr('sidon82/'+rel.as_posix(),content)
        z.writestr('sidon82/SHA256SUMS',('\n'.join(checks)+'\n').encode('utf-8'))
    with ZipFile(out) as z:
        if z.testzip() is not None: raise RuntimeError('ZIP CRC error')
        for line in z.read('sidon82/SHA256SUMS').decode().splitlines():
            digest,path=line.split('  ',1)
            if hashlib.sha256(z.read('sidon82/'+path)).hexdigest()!=digest: raise RuntimeError('member hash mismatch: '+path)
    print(out.name,'files:',len(checks),'size:',out.stat().st_size,'SHA-256:',hashlib.sha256(out.read_bytes()).hexdigest())
