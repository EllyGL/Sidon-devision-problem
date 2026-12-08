"""Generate separate CPU prefix and CUDA leaf implementations with an in-memory ABI.
Only reads the original checker/kernels; never edits production CPU sources.
"""
import argparse,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('checker',type=Path);ap.add_argument('dest',type=Path);a=ap.parse_args();a.dest.mkdir()
s=a.checker.read_text(encoding='utf-8-sig')
if hashlib.sha256(a.checker.read_bytes()).hexdigest()!='898d56fb566f759e04df289286445e70948573cf546fef5f3dcb678b1d2e635c':raise ValueError('unexpected checker version')

def rep(old,new):
 global s
 if s.count(old)!=1:raise ValueError('unexpected source at '+old)
 s=s.replace(old,new)
rep('struct Checker{','''extern "C" void leaf_init();
extern "C" void leaf_reset();
extern "C" void leaf_add(uint64_t free,const uint64_t* r,size_t n);
extern "C" void leaf_finish(uint64_t* counts,double* kernel);
struct Checker{''')
rep('auto order=rows;sort(order.begin(),order.end());check(!direct(free,k,order),"counterexample in independently explored leaf");return;', 'check(k==4&&bits(free)==40,"depth-2 leaf required");leaf_add(free,rows.data(),rows.size());return;')
rep('Index ix(argv[1]);','leaf_init();Index ix(argv[1]);')
rep('auto rows=c.roots(ix,cases.at(name));','check(c.levels==2,"depth-two certificate required");leaf_reset();auto tick=chrono::steady_clock::now();auto rows=c.roots(ix,cases.at(name));')
rep('ncuts+=records;', '''uint64_t cnt[5]={};double kernel=0;leaf_finish(cnt,&kernel);cout<<"CASE_OK\\t"<<name<<'\\t'<<records<<'\\t'<<cnt[0]<<'\\t'<<cnt[1]<<'\\t'<<cnt[2]<<'\\t'<<cnt[3]<<'\\t'<<cnt[4]<<'\\t'<<kernel<<'\\t'<<chrono::duration<double>(chrono::steady_clock::now()-tick).count()<<'\\n'<<flush;ncuts+=records;''')
rep('if(argc>4&&string(argv[4])=="--full-manifest")check(','check(')
(a.dest/'prefix.cpp').write_text(s)
s=(here/'gpu.cu').read_text().split('template<class X>struct Buf')[0]
# Unsorted rows: exact D membership is a shared-memory equality check, avoiding
# a full host-side sort per leaf. Fallback scans global list if shared cap exceeded.
rep('if(n>2048){if(!threadIdx.x)atomicAdd(over,1u);return;}if(n<3)return;', '''if(n>2048){
  if(!threadIdx.x)atomicAdd(over,1u);
  for(int ib=begin+warp;ib<end;ib+=blockDim.x/32){U B=rs[ib];if((A&B)||!(B&p2))continue;U rest=rem^B,p3=anchor(rest,ord+b*4);for(int ic=begin+lane;ic<end;ic+=32){U C=rs[ic];if((C&(A|B))||!(C&p3))continue;U D=rest^C;bool hit=false;for(int j=begin;j<end;j++)if(rs[j]==D){hit=true;break;}if(hit&&atomicCAS(count+b,0u,1u)==0){first[4*b]=A;first[4*b+1]=B;first[4*b+2]=C;first[4*b+3]=D;}}}return;}if(n<3)return;''')
rep('int lo=begin,hi=end;while(lo<hi){int md=(lo+hi)/2;if(rs[md]<D)lo=md+1;else hi=md;}if(lo<end&&rs[lo]==D)', 'if(has(list,n,D))')
(a.dest/'stream.cu').write_text(s+(here/'stream.inc').read_text())
