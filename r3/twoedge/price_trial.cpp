// Linux x86-64, C++17. twoedge <ten82.bin> <manifest.tsv> <seconds/case> <output.tsv> <witness.json>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;using Q=uint64_t;using U=unsigned __int128;using Clock=chrono::steady_clock;
int pop(Q x){return __builtin_popcountll(x);} int low(Q x){return __builtin_ctzll(x);} int take(Q& x){int p=low(x);x&=x-1;return p;} void need(bool b,const char*s){if(!b)throw runtime_error(s);}
vector<string> fields(string s,char c){istringstream in(s);vector<string> v;while(getline(in,s,c))v.push_back(s);return v;}
struct Row{uint32_t a,b,c;U mask()const{return U(a)|(U(b)<<32)|(U(c)<<64);}};struct Bucket{uint32_t base=0,size=0;};constexpr U all=(U(1)<<82)-1;
uint32_t edge(U x){return uint32_t(x&16383)|(uint32_t(x>>68)<<14);} Q mid(U x){return Q(x>>14)&((Q(1)<<54)-1);} U rebuild(uint32_t e,Q m){return U(m)<<14|U(e>>14)<<68|(e&16383);}
bool sidon(U x){U y=x;bool used[163]={};while(y){int a=Q(y)?low(Q(y)):64+low(Q(y>>64));for(U z=y;z;z&=z-1){int b=Q(z)?low(Q(z)):64+low(Q(z>>64));if(used[a+b])return false;used[a+b]=true;}y&=y-1;}return true;}
int count(U x){return pop(Q(x))+pop(Q(x>>64));}
U parse(string s){U x=0;for(auto a:fields(s,',')){int p=stoi(a)-1;need(p>=0&&p<82&&!(x&(U(1)<<p)),"bad point");x|=U(1)<<p;}return x;}
string json(U x){string s="[";for(int p=0;p<82;p++)if((x>>p)&1){if(s.size()>1)s+=',';s+=to_string(p+1);}return s+"]";}
struct Index{unordered_map<uint32_t,Bucket> bins;vector<Q> mids;
 void load(string path){ifstream f(path,ios::binary|ios::ate);need(f&&f.tellg()==streampos(17249580*12),"wrong catalog size");f.seekg(0);vector<Row> rs(17249580);f.read((char*)rs.data(),rs.size()*12);need(bool(f),"read error");for(auto r:rs)bins[edge(r.mask())].size++;uint32_t base=0;for(auto &b:bins){b.second.base=base;base+=b.second.size;b.second.size=0;}mids.resize(base);for(auto r:rs){auto &b=bins.at(edge(r.mask()));mids[b.base+b.size++]=mid(r.mask());}}
};
struct TimedOut{};
struct Search{Clock::time_point until;array<int,60> coord{};array<Q,6> chosen{};Q nodes=0,tested=0,scans=0,priced=0;int rootBranches=0,rootN=0;vector<Q> weights;array<vector<Q>,7> scratch;int price_pass=0;bool cross_tail=false;Q tailChecks=0;int proofLevels=0;vector<vector<unsigned char>> records;
 void record(int depth,const array<Q,4>& mask,int type,int limit,int options){if(depth>=proofLevels)return;vector<unsigned char> rec;rec.push_back(depth);rec.push_back(type);auto add=[&](Q x,int n){for(int j=0;j<n;j++)rec.push_back(x>>(8*j));};add(limit,2);add(options,4);for(Q x:mask)add(x,8);records.push_back(move(rec));}
 struct Branch{Q w=0;int lim=0;bool exact=false;int options=0;array<Q,4> plane{};bool weighted=false;
 int cost(Q x)const{if(!weighted)return pop(w&x);int c=0;for(int k=0;k<4;k++)c+=pop(plane[k]&x)<<k;return c;}bool ok(Q x)const{return exact?bool(w&x):cost(x)<=lim;}};
 void init(U free){int q=0;need(count(free)==60,"expected exactly 60 points");for(int p=0;p<82;p++)if((free>>p)&1)coord[q++]=p;need(q==60,"wrong remainder");for(int width=5;width<=32;width++){Q w=0;for(int i=0;i<60;i++)if(coord[i]<width||coord[i]>=82-width)w|=Q(1)<<i;weights.push_back(w);}}
 Q pack(U x)const{Q r=0;for(int i=0;i<60;i++)if((x>>coord[i])&1)r|=Q(1)<<i;return r;} U unpack(Q x)const{U r=0;while(x)r|=U(1)<<coord[take(x)];return r;}
 vector<Q> cases(const Index& ix,U used){U free=all^used;init(free);array<array<Q,256>,11> lut{};for(int i=0;i<60;i++)lut[coord[i]/8][1<<(coord[i]%8)]=Q(1)<<i;for(auto& b:lut)for(int j=1;j<256;j++)b[j]=b[j&-j]|b[j&(j-1)];vector<Q> rs;int e=edge(free);Q om=mid(used);for(int s=e;;s=(s-1)&e){auto it=ix.bins.find(s);if(it!=ix.bins.end()){auto b=it->second;for(unsigned i=b.base;i<b.base+b.size;i++){Q m=ix.mids[i];if(m&om)continue;U v=rebuild(s,m);Q r=0;for(int k=0;k<11;k++){r|=lut[k][uint8_t(v)];v>>=8;}rs.push_back(r);}}if(!s)break;}return rs;}
 // Every exact cover has a chosen row of cost at most average for ANY price vector.
 // A deterministic unique branch is the first eligible chosen row in candidate-list order.
 Branch select(Q free,int k,const vector<Q>& rs,bool root){Branch best;array<int,60> deg{};for(Q r:rs)while(r)deg[take(r)]++;int point=-1;for(Q f=free;f;){int p=take(f);if(point<0||deg[p]<deg[point])point=p;}best.w=Q(1)<<point;best.exact=true;best.options=deg[point];if(best.options<=1||rs.size()<48)return best;
 auto evaluate=[&](Branch b){int n=0;for(Q r:rs){n+=b.ok(r);if(n>=best.options)return;}b.options=n;best=b;};
 for(Q w:weights){int total=pop(w&free);if(total<k-1||total%k<k/2)continue;Branch b;b.w=w;b.lim=total/k;evaluate(b);if(!best.options)return best;}
 if((root||k==5||k==4)&&price_pass&&(root||rs.size()>=100)){// Fit point prices to the empirical mean of the cheapest rows. Integer rounding affects speed only.
 array<double,60> w{};for(int p=0;p<60;p++)w[p]=double(deg[p])*12/rs.size();
 int passes=root?price_pass:(k==5?7:3);
 for(int epoch=0;epoch<passes;epoch++){double loww=1e99,highw=-1e99;for(Q f=free;f;){int p=take(f);loww=min(loww,w[p]);highw=max(highw,w[p]);}double span=highw-loww;if(span<1e-9)break;Branch b;b.weighted=true;int sum=0;array<int,60> val{};for(Q f=free;f;){int p=take(f);val[p]=lround(15*(w[p]-loww)/span);sum+=val[p];for(int j=0;j<4;j++)if(val[p]&(1<<j))b.plane[j]|=Q(1)<<p;}b.lim=sum/k;evaluate(b);if(!best.options)return best;
 array<int,60> occ{};int cheap=0;for(Q r:rs)if(b.ok(r)){cheap++;while(r)occ[take(r)]++;}if(!cheap)break;for(int p=0;p<60;p++)w[p]+=2.0*(double(occ[p])/cheap-1.0/k);}}
 return best;}
 bool dfs(Q free,int k,vector<Q>& rs){if((nodes++&255)==0&&Clock::now()>until)throw TimedOut();if(int(rs.size())<k){record(6-k,{},3,0,0);return false;}
 if(k==2){Q p=free&-free;for(Q r:rs)if(r&p){tested++;Q tail=free^r;U actual=unpack(tail);bool ok=sidon(actual);if(cross_tail){Q diff[2]={};bool unique=true;for(U z=actual;z;z&=z-1){int p=Q(z)?low(Q(z)):64+low(Q(z>>64));for(U rest=z&(z-1);rest;rest&=rest-1){int v=(Q(rest)?low(Q(rest)):64+low(Q(rest>>64)))-p;Q bit=Q(1)<<(v%64);if(diff[v/64]&bit)unique=false;diff[v/64]|=bit;}}need(unique==ok,"tail cross-check mismatch");tailChecks++;}if(ok){chosen[4]=r;chosen[5]=tail;return true;}}return false;}
 bool root=k==6;Branch b=select(free,k,rs,root);if(root)rootBranches=b.options;array<Q,4> planes=b.plane;if(!b.weighted)planes[0]=b.w;record(6-k,planes,b.exact?0:(b.weighted?2:1),b.lim,b.options);if(!b.options)return false;if(!b.exact)priced++;int depth=6-k;
 // Stable partition: in branch i exclude all eligible rows before i. Mandatory point branches already exclude them by intersection.
 if(!b.exact)stable_partition(rs.begin(),rs.end(),[&](Q r){return b.ok(r);});auto& next=scratch[depth+1];next.reserve(rs.size());
 for(size_t i=0;i<(b.exact?rs.size():size_t(b.options));i++){Q r=rs[i];if(b.exact&&!b.ok(r))continue;if((i&127)==0&&Clock::now()>until)throw TimedOut();next.resize(rs.size());size_t n=0;size_t from=b.exact?0:i+1;scans+=rs.size()-from;Q* ptr=next.data();for(size_t j=from;j<rs.size();j++){Q s=rs[j];ptr[n]=s;n+=!(r&s);}next.resize(n);if(!dfs(free^r,k-1,next))continue;chosen[depth]=r;return true;}return false;}
};
void selftest(){
 // Six disjoint ten-mark rows from the first six colors of the published 81-point certificate (trim the 11s).
 vector<string> lines={"1,3,12,28,38,43,46,60,66,67","2,26,27,29,35,47,58,63,73,77","4,14,18,21,33,34,39,61,70,72","5,9,15,20,23,42,54,55,71,78","6,17,19,31,49,52,53,59,68,76","7,8,11,16,30,37,48,50,65,75"};
 U allrows=0;vector<U> base;for(string line:lines){U x=parse(line);need(count(x)==10&&sidon(x)&&!(allrows&x),"fixture invalid");base.push_back(x);allrows|=x;}
 Search s;s.init(allrows);s.price_pass=12;s.cross_tail=true;s.until=Clock::now()+chrono::seconds(10);vector<Q> v;for(U x:base)v.push_back(s.pack(x));auto missing=v;missing.erase(missing.begin()+1);need(!s.dfs((Q(1)<<60)-1,6,missing),"failed missing-row fixture");
 // Generic negative based on absent support for one point, and positive with many non-solution rows.
 for(size_t a=0;a<base.size();a++)for(size_t b=0;b<base.size();b++)if(a!=b){for(Q old=v[a];old;){int i=take(old);for(Q news=v[b];news;){int j=take(news);Q z=v[a]^(Q(1)<<i)^(Q(1)<<j);if(sidon(s.unpack(z)))v.push_back(z);}}}
 sort(v.begin(),v.end());v.erase(unique(v.begin(),v.end()),v.end());auto hole=v;hole.erase(remove_if(hole.begin(),hole.end(),[](Q x){return x&1;}),hole.end());need(!s.dfs((Q(1)<<60)-1,6,hole),"failed absent-support fixture");need(s.dfs((Q(1)<<60)-1,6,v),"missed positive");Q seen=0;for(Q x:s.chosen){need(pop(x)==10&&!(x&seen)&&sidon(s.unpack(x)),"returned invalid ten");seen|=x;}need(seen==(Q(1)<<60)-1&&s.tailChecks,"positive coverage/tail");cout<<"PASS positive and two negative fixtures; rows="<<v.size()<<" tail_checks="<<s.tailChecks<<'\n';
}
int main(int n,char**v){try{if(n==2&&string(v[1])=="--selftest"){selftest();return 0;}need(n>=6,"twoedge ten82.bin manifest.tsv seconds_per_case output.tsv witness.json [price_passes]");int proofDepth=n>9?stoi(v[9]):0;need(proofDepth>=0&&proofDepth<=4,"proof depth must be 0..4");ofstream cert;if(proofDepth){need(n>8&&!ifstream(v[8]),"proof output must be fresh");cert.open(v[8],ios::binary);cert.write("T2CUT001",8);need(bool(cert),"proof open");}Index ix;ix.load(v[1]);ifstream in(v[2]);need(bool(in),"manifest open");need(!ifstream(v[4])&&!ifstream(v[5]),"output path exists");ofstream out(v[4]);need(bool(out),"output open");out<<"case\tstatus\troots\tbranches\tnodes\tleaves\tscans\tpriced\tseconds\n";string line;while(getline(in,line)){if(!line.empty()&&line.back()=='\r')line.pop_back();if(line.empty()||line[0]=='#')continue;auto t=Clock::now();auto col=fields(line,'\t');need(col.size()==5&&col[1]=="82"&&col[2]=="11,11,10,10,10,10,10,10","manifest format");auto g=fields(col[3],'/');need(g.size()==2,"wrong groups");U a=parse(g[0]),b=parse(g[1]);need(count(a)==11&&count(b)==11&&!(a&b)&&sidon(a)&&sidon(b),"illegal fixed rulers");Search s;s.price_pass=n>6?stoi(v[6]):10;s.cross_tail=n>7&&stoi(v[7])!=0;s.proofLevels=proofDepth;s.until=t+chrono::milliseconds(int(1000*stod(v[3])));auto rs=s.cases(ix,a|b);s.rootN=rs.size();if(proofDepth)sort(rs.begin(),rs.end());bool found=false;string status;try{found=s.dfs((Q(1)<<60)-1,6,rs);status=found?"witness":"exhausted";}catch(TimedOut&){status="budget";}if(proofDepth&&status=="exhausted"){uint32_t nameSize=col[0].size(),records=s.records.size(),d=proofDepth;cert.write((char*)&nameSize,4);cert.write(col[0].data(),nameSize);cert.write((char*)&d,4);cert.write((char*)&records,4);for(auto& x:s.records)cert.write((char*)x.data(),x.size());cert.flush();need(bool(cert),"proof write");}out<<col[0]<<'\t'<<status<<'\t'<<s.rootN<<'\t'<<s.rootBranches<<'\t'<<s.nodes<<'\t'<<s.tested<<'\t'<<s.scans<<'\t'<<s.priced<<'\t'<<chrono::duration<double>(Clock::now()-t).count()<<'\n'<<flush;if(found){ofstream w(v[5]);w<<'['<<json(a)<<','<<json(b);for(Q r:s.chosen)w<<','<<json(s.unpack(r));w<<"]\n";w.close();need(bool(w),"witness write");break;}}need(in.eof()||bool(ifstream(v[5])),"manifest read failure");out.close();need(bool(out),"output write");return 0;}catch(exception const&e){cerr<<e.what()<<'\n';return 2;}}
