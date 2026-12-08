// Bounded single-GPU exact four-row cover for independently reconstructed cut leaves.
// nvcc -O3 -std=c++17 -arch=sm_90 gpu.cu -o t2gpu
#include <cuda_runtime.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using U=unsigned long long;using I=unsigned;using namespace std;using T=chrono::steady_clock;
#define CU(z) do{cudaError_t e=(z);if(e!=cudaSuccess)throw runtime_error(string(#z)+": "+cudaGetErrorString(e));}while(0)
static void req(bool b,const char*s){if(!b)throw runtime_error(s);}double dur(T::time_point t){return chrono::duration<double>(T::now()-t).count();}
// Rarest four anchor positions given the full frontier list (ties by coordinate).
// The order affects speed, not completeness. One CTA per 40-point problem.
__global__ void taskify(const U*rs,const I*offset,const U*free,unsigned char*piv,uint2*tasks,I*nt){
  int b=blockIdx.x,t=threadIdx.x;I s=offset[b],end=offset[b+1];__shared__ int deg[60];__shared__ U p;
  for(int j=t;j<60;j+=blockDim.x)deg[j]=0;__syncthreads();
  for(I i=s+t;i<end;i+=blockDim.x){for(U r=rs[i];r;r&=r-1)atomicAdd(deg+__ffsll(r)-1,1);}__syncthreads();
  if(t==0){U f=free[b];for(int h=0;h<4;h++){int q=-1;for(U v=f;v;v&=v-1){int j=__ffsll(v)-1;if(q<0||deg[j]<deg[q])q=j;}piv[b*4+h]=q;f^=1ull<<q;}p=1ull<<piv[b*4];}__syncthreads();
  for(I i=s+t;i<end;i+=blockDim.x)if(rs[i]&p)tasks[atomicAdd(nt,1u)]=make_uint2(b,i);
}
__device__ U anchor(U rem,const unsigned char* order){for(int i=0;i<4;++i){U p=1ull<<order[i];if(rem&p)return p;}return rem&-rem;}
__device__ bool has(const U*rs,int n,U x){for(int i=0;i<n;i++)if(rs[i]==x)return true;return false;}
// One CTA per mandatory first row A; after filtering rows disjoint from A
// into shared memory each warp exhausts several forced second rows B. For
// each eligible C the only D is free ^ A ^ B ^ C; binary lookup in full
// sorted root rows is valid since D is disjoint from A,B,C by construction.
__global__ void solve(const U*rs,const I*offs,const U*free,const unsigned char*ord,const uint2*tasks,I*count,U*first,I*over){
 int job=blockIdx.x,lane=threadIdx.x%32,warp=threadIdx.x/32;uint2 task=tasks[job];int b=task.x,begin=offs[b],end=offs[b+1];U A=rs[task.y],rem=free[b]^A,p2=anchor(rem,ord+b*4);__shared__ I n;extern __shared__ U list[];if(threadIdx.x==0)n=0;__syncthreads();
 for(int j=begin+threadIdx.x;j<end;j+=blockDim.x){U y=rs[j];if(!(y&A)){I k=atomicAdd(&n,1u);if(k<2048)list[k]=y;}}__syncthreads();
 if(n>2048){if(!threadIdx.x)atomicAdd(over,1u);return;}if(n<3)return;
 for(unsigned z=warp;z<n;z+=blockDim.x/32){U B=list[z];if(!(B&p2))continue;U rest=rem^B,p3=anchor(rest,ord+b*4);for(unsigned j=lane;j<n;j+=32){U C=list[j];if((C&B)||!(C&p3))continue;U D=rest^C;int lo=begin,hi=end;while(lo<hi){int md=(lo+hi)/2;if(rs[md]<D)lo=md+1;else hi=md;}if(lo<end&&rs[lo]==D){if(atomicCAS(count+b,0u,1u)==0){first[4*b]=A;first[4*b+1]=B;first[4*b+2]=C;first[4*b+3]=D;}}}}
}
template<class X>struct Buf{X*p=nullptr;size_t n;explicit Buf(size_t z):n(max(size_t(1),z)){CU(cudaMalloc((void**)&p,n*sizeof(X)));}~Buf(){cudaFree(p);}void in(const X*x,size_t z){if(z)CU(cudaMemcpy(p,x,z*sizeof(X),cudaMemcpyHostToDevice));}void out(X*x,size_t z){if(z)CU(cudaMemcpy(x,p,z*sizeof(X),cudaMemcpyDeviceToHost));}void zero(){CU(cudaMemset(p,0,n*sizeof(X)));}};
struct Stats{U leaves=0,rows=0,tasks=0,solutions=0,batches=0;double gpu_s=0,wall_s=0;};
struct Group{vector<U> rs,free;vector<I> offs{0};};
Stats batch(Group&g,bool fixture){Stats v;auto ts=T::now();I n=g.free.size();Buf<U> drows(g.rs.size()),df(n),w(4*n);Buf<I> off(n+1),ct(n),nt(1),over(1);Buf<unsigned char> order(4*n);Buf<uint2> jobs(g.rs.size());drows.in(g.rs.data(),g.rs.size());df.in(g.free.data(),n);off.in(g.offs.data(),n+1);ct.zero();nt.zero();over.zero();cudaEvent_t a,b,c,d;CU(cudaEventCreate(&a));CU(cudaEventCreate(&b));CU(cudaEventCreate(&c));CU(cudaEventCreate(&d));CU(cudaEventRecord(a));taskify<<<n,128>>>(drows.p,off.p,df.p,order.p,jobs.p,nt.p);CU(cudaGetLastError());CU(cudaEventRecord(b));I nj=0;nt.out(&nj,1);CU(cudaEventRecord(c));if(nj){solve<<<nj,128,2048*sizeof(U)>>>(drows.p,off.p,df.p,order.p,jobs.p,ct.p,w.p,over.p);CU(cudaGetLastError());}CU(cudaEventRecord(d));CU(cudaEventSynchronize(d));float ms1=0,ms2=0;CU(cudaEventElapsedTime(&ms1,a,b));CU(cudaEventElapsedTime(&ms2,c,d));CU(cudaEventDestroy(a));CU(cudaEventDestroy(b));CU(cudaEventDestroy(c));CU(cudaEventDestroy(d));I ov=0;over.out(&ov,1);req(!ov,"shared list cap exceeded: UNKNOWN, do not count this batch");vector<I> out(n);ct.out(out.data(),n);vector<U> res(4*n);w.out(res.data(),4*n);if(fixture)req(n==2&&out[0]==1&&out[1]==0,"GPU positive/negative controls failed");for(unsigned i=0;i<n;i++)if(out[i]){U covered=0;for(int j=0;j<4;j++){U r=res[4*i+j];req(!(r&covered)&&std::binary_search(g.rs.begin()+g.offs[i],g.rs.begin()+g.offs[i+1],r),"false GPU hit");covered|=r;}req(covered==g.free[i],"false GPU cover");if(!fixture){cerr<<"HIT compact masks: "<<i<<' '<<res[4*i]<<' '<<res[4*i+1]<<' '<<res[4*i+2]<<' '<<res[4*i+3]<<'\n';throw runtime_error("STOP: independently reconstruct positive case, not negative");}v.solutions+=out[i];}v.leaves=n;v.rows=g.rs.size();v.tasks=nj;v.gpu_s=(ms1+ms2)*.001;v.wall_s=dur(ts);v.batches=1;return v;}
int main(int ac,char**av){try{req(ac==2,"t2gpu frontier.bin (benchmark, negative reference and fixtures only)");cudaDeviceProp prop{};CU(cudaGetDeviceProperties(&prop,0));cout<<"device="<<prop.name<<" cc="<<prop.major<<'.'<<prop.minor<<" runtime="<<CUDART_VERSION<<'\n';Group toy;U f=(1ull<<40)-1;toy.free={f,f};U x=(1ull<<10)-1;for(int i=0;i<4;i++)toy.rs.push_back(x<<(10*i));toy.offs.push_back(4);for(int i=0;i<3;i++)toy.rs.push_back(x<<(10*i));toy.offs.push_back(7);batch(toy,true);cout<<"positive(1 exact cover) and missing-row(0) controls PASS\n";
 ifstream in(av[1],ios::binary);char sig[8];in.read(sig,8);req(in&&!memcmp(sig,"T2FRONT1",8),"bad frontier header");Stats total;auto start=T::now();while(in.peek()!=EOF){Group g;while(in.peek()!=EOF&&g.rs.size()<2400000&&g.free.size()<4096){U fm;I n;in.read((char*)&fm,8);in.read((char*)&n,4);req(bool(in)&&__builtin_popcountll(fm)==40&&fm>>60==0&&n<10000000,"invalid leaf");I pos=g.rs.size();g.rs.resize(pos+n);in.read((char*)(g.rs.data()+pos),8*n);req(bool(in),"truncated leaf");sort(g.rs.begin()+pos,g.rs.end());req(std::adjacent_find(g.rs.begin()+pos,g.rs.end())==g.rs.end(),"duplicate candidate");for(I j=pos;j<pos+n;j++)req(!(g.rs[j]&~fm)&&__builtin_popcountll(g.rs[j])==10,"invalid candidate");g.free.push_back(fm);g.offs.push_back(pos+n);}auto s=batch(g,false);total.batches++;total.leaves+=s.leaves;total.rows+=s.rows;total.tasks+=s.tasks;total.gpu_s+=s.gpu_s;total.wall_s+=s.wall_s;}
 req(in.eof()&&!in.bad(),"input error");req(total.leaves==20576 && total.rows==56411753,"incomplete or wrong benchmark frontier");cout<<"complete_batches="<<total.batches<<" leaves="<<total.leaves<<" rows="<<total.rows<<" first_tasks="<<total.tasks<<" hits=0 kernel_s="<<total.gpu_s<<" incl_alloc_transfers_s="<<total.wall_s<<" incl_host_sort_io_s="<<dur(start)<<'\n';return 0;}catch(const exception&e){cerr<<"ERROR/UNKNOWN: "<<e.what()<<'\n';return 2;}}
