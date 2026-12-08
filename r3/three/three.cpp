// C++17; complete [82] profile 11^3 10^4 9, both endpoints unconstrained.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std; using u32=uint32_t; using u64=uint64_t; using T=chrono::steady_clock;
double sec(T::time_point t){return chrono::duration<double>(T::now()-t).count();}
void need(bool b,const string&s){if(!b)throw runtime_error(s);} int pc(u32 x){return __builtin_popcount(x);} int pop(u64 x){return __builtin_popcountll(x);}
struct B{u64 l;u32 h;bool operator==(B b)const{return l==b.l&&h==b.h;}};struct Hash{size_t operator()(B b)const{return (b.l^(b.l>>23)^(u64(b.h)*0x9e3779b97f4a7c15ULL));}};
constexpr B full{~0ULL,(1u<<18)-1}; B operator|(B a,B b){return{a.l|b.l,a.h|b.h};} B operator^(B a,B b){return{a.l^b.l,a.h^b.h};} bool dis(B a,B b){return !(a.l&b.l)&&!(a.h&b.h);} bool has(B a,int i){return i<64?((a.l>>i)&1):((a.h>>(i-64))&1);} void put(B&a,int i){if(i<64)a.l|=1ULL<<i;else a.h|=1u<<(i-64);}int cnt(B a){return pop(a.l)+pc(a.h);} vector<int> pts(B b){vector<int> x;for(int i=0;i<82;i++)if(has(b,i))x.push_back(i+1);return x;}
bool sidon(B b){ // enumerate each positive difference once; no 64-bit shift by 64
  u64 sl=0,sh=0,rev=0,rh=0;int last=0;
  for(u64 word=b.l;word;word&=word-1){int i=__builtin_ctzll(word),d=i-last;u64 lo=rev<<d,hi=d?((rh<<d)|(rev>>(64-d))):rh;if((lo&sl)||(hi&sh))return false;sl|=lo;sh|=hi;rev=lo|1;rh=hi;last=i;}
  for(u32 word=b.h;word;word&=word-1){int i=64+__builtin_ctz(word),d=i-last;u64 lo=d>=64?0:rev<<d,hi=d>=64?rev<<(d-64):((rh<<d)|(rev>>(64-d)));if((lo&sl)||(hi&sh))return false;sl|=lo;sh|=hi;rev=lo|1;rh=hi;last=i;}return true;}
u32 edge(B a){return u32(a.l&16383)|((a.h>>4)<<14);} u64 middle(B a){return (a.l>>14)|(u64(a.h&15)<<50);} B restore(u32 e,u64 m){return{(m<<14)|(e&16383),u32(m>>50)|((e>>14)<<4)};}
string arr(B b){ostringstream s;s<<'[';bool first=true;for(int x:pts(b)){if(!first)s<<',';s<<x;first=false;}s<<']';return s.str();}
struct Raw{u32 a,b,h; B bits()const{return{u64(a)|(u64(b)<<32),h};}};static_assert(sizeof(Raw)==12,"raw layout");
vector<Raw> readcat(string path,size_t count){uint16_t endian=1;need(*(unsigned char*)&endian==1,"little-endian host required");ifstream in(path,ios::binary|ios::ate);need(in&&in.tellg()==streampos(count*12),"wrong catalogue size: "+path);in.seekg(0);vector<Raw> v(count);in.read((char*)v.data(),count*12);need(bool(in),"catalogue short read");return v;}
// 28 endpoint positions. In a fixed family, every eligible 10-row's edge
// mask is a submask of the free edge; screen 54 middle bits using one AND.
struct Entry{u32 off=0,len=0;};struct Index{
 vector<u64> mids;unordered_map<u32,Entry> bins;
 void load(string p){auto rows=readcat(p,17249580);for(auto r:rows){u32 e=edge(r.bits());need(e!=0,"unexpected zero edge bucket");++bins[e].len;}u32 cur=0;for(auto &kv:bins){kv.second.off=cur;cur+=kv.second.len;kv.second.len=0;}mids.resize(cur);for(auto r:rows){B b=r.bits();auto &a=bins[edge(b)];mids[a.off+a.len++]=middle(b);}}
};
struct Group{u32 edge;vector<u64> m;};struct Case{
 vector<Group> groups;vector<int> bysub;vector<u32> unpack;B freeb{};u64 fmid=0;u32 fedge=0;u64 root=0,patterns=0,tails=0;array<B,5> ans{};array<int,4> chosen{};
 void prep(const Index&ix,B free){freeb=free;fmid=middle(free);fedge=edge(free);int bits=pc(fedge);need(bits<=22,"abnormally many free edges");u32 n=1u<<bits;unpack.resize(n);bysub.assign(n,-1);unpack[0]=0;array<u32,28> pos{};int i=0;for(u32 x=fedge;x;x&=x-1)pos[i++]=x&-x;
 for(u32 c=1;c<n;++c){u32 e=unpack[c]=unpack[c&(c-1)]|pos[__builtin_ctz(c)];auto it=ix.bins.find(e);if(it==ix.bins.end())continue;auto b=it->second;Group g{e,{}};for(u32 j=b.off;j<b.off+b.len;++j){u64 m=ix.mids[j];if(!(m&~fmid))g.m.push_back(m);}if(!g.m.empty()){root+=g.m.size();bysub[c]=(int)groups.size();groups.push_back(move(g));}}
 }
 bool real(){++patterns;auto idx=chosen;sort(idx.begin(),idx.end(),[&](int a,int b){return groups[a].m.size()<groups[b].m.size();});auto &A=groups[idx[0]],&B0=groups[idx[1]],&C=groups[idx[2]],&D=groups[idx[3]];u32 e=fedge^(A.edge|B0.edge|C.edge|D.edge);for(u64 a:A.m)for(u64 b:B0.m){if(a&b)continue;u64 ab=a|b;for(u64 c:C.m){if(ab&c)continue;u64 abc=ab|c;for(u64 d:D.m){if(abc&d)continue;++tails;B tail=restore(e,fmid^(abc|d));if(sidon(tail)){ans={restore(A.edge,a),restore(B0.edge,b),restore(C.edge,c),restore(D.edge,d),tail};return true;}}}}return false;}
 // Decreasing compact mask order counts each quartet exactly once. Every
 // allowed 10 has a nonempty edge (validated from catalogue); disjoint 10s
 // therefore never share the same edge key. Submask monotonicity: c<prev
 // implies all later selected masks fit below the highest set bit of prev.
 bool dfs(int depth,u32 avail,u32 prev){int left=4-depth;if(pc(avail)<left)return false;u32 ceiling=~0u;if(prev){int k=32-__builtin_clz(prev);ceiling=(1u<<k)-1;}avail&=ceiling;if(pc(avail)<left)return false;
 for(u32 sub=avail;sub;sub=(sub-1)&avail){if(prev&&sub>=prev)continue;int g=bysub[sub];if(g<0)continue;chosen[depth]=g;if(depth==3?real():dfs(depth+1,avail^sub,sub))return true;}return false;}
 bool solve(){return dfs(0,(u32)bysub.size()-1,0);}
};
vector<string> split(const string&s,char c){istringstream ss(s);vector<string> v;string x;while(getline(ss,x,c))v.push_back(x);return v;}
struct Catalog{vector<B> r;vector<int> flip;vector<vector<int>> g;unordered_map<B,int,Hash> map;
 void load(string p){for(auto row:readcat(p,8214)){B b=row.bits();need(cnt(b)==11&&sidon(b)&&!(b.h>>18),"bad eleven");need(map.emplace(b,int(r.size())).second,"duplicate eleven");r.push_back(b);}for(B b:r){B f{};for(int x:pts(b))put(f,82-x);flip.push_back(map.at(f));}g.resize(r.size());for(int i=0;i<(int)r.size();++i)for(int j=i+1;j<(int)r.size();++j)if(dis(r[i],r[j]))g[i].push_back(j);}
 bool canon(int i,int j,int k)const{array<int,3>a{flip[i],flip[j],flip[k]};sort(a.begin(),a.end());return array<int,3>{i,j,k}<=a;}
};
struct Args{string ten,eleven,mode,manifest,output;int id=0,count=1;};
// Idempotent shard: write a NEW attempt file, mark complete only if EOF and
// checked expected counters; after interrupt rerun same shard to a new path.
int main(int argc,char**v){try{
 if(argc==2&&string(v[1])=="--selftest"){ // A 49-point positive/negative, independent of the 11-catalog.
  vector<vector<int>> gs={{2,26,27,29,35,47,58,63,73,77},{4,14,18,21,33,34,39,61,70,72},{6,17,19,31,49,52,53,59,68,76},{1,3,12,28,38,43,46,60,66,67},{10,24,32,41,44,45,51,69,74}};Index ix;B free{};for(int n=0;n<5;n++){B b{};for(int x:gs[n])put(b,x-1);need(dis(b,free)&&sidon(b),"bad fixture");free=free|b;if(n<4){ix.bins[edge(b)]={u32(ix.mids.size()),1};ix.mids.push_back(middle(b));}}Case ca;ca.prep(ix,free);need(ca.solve(),"missed positive");B sum{};for(int i=0;i<5;i++){auto b=ca.ans[i];need(cnt(b)==(i==4?9:10)&&dis(b,sum)&&sidon(b),"invalid recovered group");sum=sum|b;}need(sum==free,"bad coverage");ix.bins.erase(edge(ca.ans[0]));Case neg;neg.prep(ix,free);need(!neg.solve(),"missed negative");for(unsigned m=0;m<65536;m++){B b{};bool used[165]={};bool ok=true;for(int i=0;i<16;i++)if(m>>i&1)put(b,55+i);auto p=pts(b);for(int i:p)for(int j:p)if(i<=j){if(used[i+j])ok=false;used[i+j]=true;}need(ok==sidon(b),"Sidon mismatch");}cout<<"PASS positive + missing-row negative + 65536 Sidon cross-word masks\n";return 0;}
 need(argc==8,"Usage: three ten82.bin r82.bin {all|-or-manifest.tsv} shard-id shard-count out.tsv witness.json");string mode=v[3],out=v[6],wit=v[7];int id=stoi(v[4]),parts=stoi(v[5]);need(parts>0&&id>=0&&id<parts,"bad shard");need(!ifstream(out)&&!ifstream(wit),"output and witness must be new paths");ifstream mf;if(mode!="all"){mf.open(mode);need(bool(mf),"missing manifest");}T::time_point t=T::now();Catalog c;c.load(v[2]);Index ix;ix.load(v[1]);ofstream log(out);need(bool(log),"cannot open log");log<<"# three-v1 endpoint=0 shard="<<id<<"/"<<parts<<" mode="<<mode<<"\nordinal\ti\tj\tk\tstatus\troot_tens\tkey_quads\tcandidate_tails\tseconds\n";u64 seen=0,done=0,raw=0,found=0;bool stop=false;
 auto visit=[&](int i,int j,int k){need(i>=0&&i<j&&j<k&&k<(int)c.r.size()&&dis(c.r[i],c.r[j])&&dis(c.r[i],c.r[k])&&dis(c.r[j],c.r[k]),"invalid triple");u64 idx=seen++;if(idx%parts!=(u64)id)return;auto ts=T::now();Case a;a.prep(ix,full^(c.r[i]|c.r[j]|c.r[k]));bool yes=a.solve();if(yes){ofstream w(wit);w<<'['<<arr(c.r[i])<<','<<arr(c.r[j])<<','<<arr(c.r[k]);for(B b:a.ans)w<<','<<arr(b);w<<"]\n";w.close();need(bool(w),"witness write");++found;stop=true;}log<<idx<<'\t'<<i<<'\t'<<j<<'\t'<<k<<'\t'<<(yes?"witness":"exhausted")<<'\t'<<a.root<<'\t'<<a.patterns<<'\t'<<a.tails<<'\t'<<sec(ts)<<'\n';++done;if((done&31)==0||yes){log.flush();need(bool(log),"log flush failed");}};
 if(mode=="all"){for(int i=0;i<(int)c.r.size()&&!stop;++i)for(int j:c.g[i]){if(stop)break;for(int k:c.g[j])if(dis(c.r[i],c.r[k])){++raw;if(c.canon(i,j,k))visit(i,j,k);if(stop)break;}}if(!stop)need(seen==6769011&&raw==13538022,"orbit census mismatch");}
 else{string l;while(!stop&&getline(mf,l)){if(!l.empty()&&l.back()=='\r')l.pop_back();if(l.empty()||l[0]=='#')continue;auto f=split(l,'\t');need(f.size()==5&&f[1]=="82"&&f[2]=="11,11,11,10,10,10,10,9"&&(f[4]=="0"||f[4]=="1"),"bad manifest profile");auto groups=split(f[3],'/');need(groups.size()==3,"bad groups");array<int,3> ids{};for(int z=0;z<3;z++){B b{};for(auto x:split(groups[z],',')){int t=stoi(x);need(t>=1&&t<=82&&!has(b,t-1),"bad point");put(b,t-1);}ids[z]=c.map.at(b);}sort(ids.begin(),ids.end());visit(ids[0],ids[1],ids[2]);}need(mf.eof()||stop,"manifest read failure");}
 if(!stop){u64 expected=seen/u64(parts)+(u64(id)<seen%u64(parts));need(done==expected,"coverage mismatch");}log<<"# "<<(stop?"WITNESS":"COMPLETE")<<" seen="<<seen<<" done="<<done<<" raw="<<raw<<" elapsed_s="<<sec(t)<<'\n';log.close();need(bool(log),"log write failure");cout<<"done="<<done<<" witness="<<found<<" elapsed_s="<<sec(t)<<'\n';return 0;
 }catch(exception const&e){cerr<<"ERROR: "<<e.what()<<'\n';return 2;}}
