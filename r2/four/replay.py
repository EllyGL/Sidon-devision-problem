"""Windows x64: rebuild, run both complete methods, compare outcomes, and check every residual."""
import os, subprocess, sys, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
CSC=Path(os.environ.get('WINDIR','C:/Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'

def run(*args,output=None):
    print('>',*args,flush=True)
    subprocess.run(list(map(str,args)),cwd=HERE,stdout=output,check=True,timeout=1800)

def app(name,*args,**kw):run(HERE/(name+'.exe'),*args,**kw)

def main():
    begin=time.monotonic()
    for src in ('Gen','Quad','Search','IndGen','IndCheck','Compare'):
        run(CSC,'/nologo','/optimize+','/platform:x64',src+'.cs')
    app('Gen',7,3,'toy.bin');app('IndGen',7,3,'itoy.bin');app('Compare','toy.bin','itoy.bin')
    with (HERE/'split-test.log').open('wb') as f:app('Search','test',output=f)
    run(sys.executable,'testsplit.py')
    app('Gen',81,11,'r81.bin');app('Quad',81,0,'r81.bin','q81.bin')
    app('Gen',82,11,'r82.bin');app('Gen',82,10,'ten82.bin');app('Quad',82,0,'r82.bin','all82.bin')
    app('Search',0,258227,1740,'all82.bin','full')
    app('IndGen',82,11,'ind11.bin');app('IndGen',82,10,'ind10.bin')
    app('Compare','r82.bin','ind11.bin');app('Compare','ten82.bin','ind10.bin');app('IndCheck',0,8214,'ind.resid')
    run(sys.executable,'evidence.py');run(sys.executable,'verify_five.py');run(sys.executable,'verify_residuals.py','--stride',1)
    print(f'full replay completed in {time.monotonic()-begin:.1f}s',flush=True)
if __name__=='__main__':main()
