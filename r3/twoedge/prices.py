"""Independent exploratory integer price oracle for LO case, stdout only."""
import numpy as np
from pathlib import Path
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
import sys,time

def price(mask,rows):
    n=len(rows);points=[p for p in range(82) if mask>>p&1];ncols=60
    A=np.empty((n,ncols),dtype='i1')
    for i,p in enumerate(points):A[:,i]=((rows['l']>>p if p<64 else rows['h']>>(p-64))&1)
    y=np.array([min(p,81-p) for p in points]);y=1/(y+1);y=y/y.mean()
    t=time.perf_counter();gen=np.random.default_rng(42);active=gen.choice(n,min(n,1000),replace=False);cost=np.r_[np.zeros(ncols),-1.0];AA=A.astype('f4');stats=[];best=n
    for k in range(45):
        s=linprog(cost,A_ub=np.c_[-A[active].astype('f8'),np.ones(len(active))],b_ub=np.zeros(len(active)),A_eq=[np.r_[np.ones(ncols),0]],b_eq=[1],bounds=[(0,None)]*(ncols+1),method='highs');assert s.success
        d=s.x[:-1];u=AA@d.astype('f4');lim=np.quantile(u,.001);take=np.argpartition(u,min(149,n-1))[:150];active=np.union1d(active,take);low=(u<1/6+1e-7).sum();best=min(best,low)
        if k%4==0:stats.append((k,round(s.x[-1],4),int(low),len(active)))
        if s.x[-1]<=1/6+1e-9 or min(u)>1/6+1e-6:break
    print('n=',n,'dual',stats,'best',best,'seconds',time.perf_counter()-t,flush=True)
if __name__=='__main__':
    raw=np.fromfile('../../r2/four/ten82.bin',dtype=np.dtype([('l','<u8'),('h','<u4')]));
    for line in Path('../two/test-remain.tsv').read_text().splitlines()[:3]:
        mask=sum(1<<(int(x)-1) for x in line.split('\t')[3].replace('/',',').split(','));sel=(raw['l']&(mask%(1<<64))==0)&(raw['h']&(mask>>64)==0);price(((1<<82)-1)^mask,raw[sel])
