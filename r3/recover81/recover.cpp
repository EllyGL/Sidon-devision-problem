// g++ -std=c++17 -O3 -march=native -DNDEBUG recover.cpp -o recover
// See README for the exact input, stdout and shard protocol.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
using Q=uint64_t;
using U=unsigned __int128;
struct M { Q l=0,h=0; bool dis(M b)const{return !(l&b.l)&&!(h&b.h);} M operator|(M b)const{return {l|b.l,h|b.h};} bool operator<(M b)const{return h==b.h?l<b.l:h<b.h;} bool operator==(M b)const{return l==b.l&&h==b.h;} U bits()const{return U(h)<<64|l;} };
static constexpr U full=(U(1)<<81)-1;
static M mask(U u){return {Q(u),Q(u>>64)};}
static int low(U x){return Q(x)?__builtin_ctzll(Q(x)):64+__builtin_ctzll(Q(x>>64));}
static M reflect(M x){U y=0;for(U z=x.bits();z;z&=z-1)y|=U(1)<<(80-low(z));return mask(y);}
static vector<M> load(const string& path,size_t want){
    ifstream f(path,ios::binary);if(!f)throw runtime_error("cannot open "+path);vector<M> v;v.reserve(want);
    // Linux/EPYC is little endian; 12 bytes on disk independently of struct padding.
    Q l;uint32_t h;while(f.read(reinterpret_cast<char*>(&l),8)){if(!f.read(reinterpret_cast<char*>(&h),4))throw runtime_error("truncated record");if(h>=1u<<18)throw runtime_error("bits above 82");if(h<(1u<<17))v.push_back({l,h});}if(f.gcount()||v.size()!=want)throw runtime_error("unexpected catalog size "+path);return v;
}
using Triple=array<int,3>;
static vector<M> big,ten,cs;
static vector<Triple> triples;
static int positive;
static M group(const vector<int>& p){U x=0;for(int v:p)x|=U(1)<<(v-1);return mask(x);}
static void enumerate(){
    sort(big.begin(),big.end());if(adjacent_find(big.begin(),big.end())!=big.end())throw runtime_error("duplicate 11 ruler");
    auto id=[](M x){auto it=lower_bound(big.begin(),big.end(),x);if(it==big.end()||!(*it==x))throw runtime_error("missing ruler");return int(it-big.begin());};
    vector<int> mirror;vector<vector<int>> nb(big.size());for(size_t i=0;i<big.size();i++){mirror.push_back(id(reflect(big[i])));for(size_t j=i+1;j<big.size();j++)if(big[i].dis(big[j]))nb[i].push_back(j);}
    Triple seed={id(group({1,3,12,28,38,43,46,60,66,67,79})),id(group({5,9,15,20,23,42,54,55,71,78,80})),id(group({7,8,11,16,30,37,48,50,65,75,81}))};sort(seed.begin(),seed.end());
    auto reflected=[&](Triple t){Triple s={mirror[t[0]],mirror[t[1]],mirror[t[2]]};sort(s.begin(),s.end());return s;};seed=min(seed,reflected(seed));positive=-1;
    for(int i=0;i<int(big.size());i++)for(int j:nb[i])for(int k:nb[j])if(big[i].dis(big[k])){Triple t={i,j,k};if(reflected(t)<t)continue;if(t==seed)positive=triples.size();triples.push_back(t);}
    if(triples.size()!=621365||positive<0)throw runtime_error("triple or seed check failed");
}
// Dense 12+12 bit boundary index. mem~64MiB offsets, ~180MiB flat rows.
static constexpr int width=12,keys=1<<(2*width),bm=(1<<width)-1;
static int key(M x){return (x.l&bm)|((x.h>>(17-width))<<width);}
static vector<int> off;
static void build(vector<M> input){
    off.assign(keys+1,0);for(M m:input)off[key(m)+1]++;for(int i=1;i<=keys;i++)off[i]+=off[i-1];auto cur=off;ten.resize(input.size());for(M m:input)ten[cur[key(m)]++]=m;
}
static array<M,8> groups;static array<int,18> marks;
static Q hits=0,n3=0,n2=0,n10=0,rows=0;static int current;
static void print_group(M m){cout<<'[';bool first=true;for(U x=m.bits();x;x&=x-1){if(!first)cout<<',';cout<<low(x)+1;first=false;}cout<<']';}
static void solution(U a,U b){groups[6]=mask(a);groups[7]=mask(b);hits++;cout<<"{\"case\":"<<current<<",\"parts\":[";for(int i=0;i<8;i++){if(i)cout<<',';print_group(groups[i]);}cout<<"]}\n"<<flush;}
// Bit j in A or B denotes an already colored mark at position j. Shifted reverse masks expose new positive differences.
static void split(int i,int na,int nb,U a,U b,U revA,U revB,U diffA,U diffB){
    if(i==18){solution(a,b);return;}
    int p=marks[i],gap=i?p-marks[i-1]:0;U bit=U(1)<<p;revA<<=gap;revB<<=gap;
    if(na<9&&!(revA&diffA))split(i+1,na+1,nb,a|bit,b,revA|1,revB,diffA|revA,diffB);
    if(i&&nb<9&&!(revB&diffB))split(i+1,na,nb+1,a,b|bit,revA,revB|1,diffA,diffB|revB);
}
static void finish(M occ){U left=full^occ.bits();int i=0;for(U z=left;z;z&=z-1)marks[i++]=low(z);if(i!=18)throw runtime_error("bad remainder");if(marks[17]-marks[1]<44||marks[16]-marks[0]<44)return;split(0,0,0,0,0,0,0,0,0);}
static vector<vector<int>> neighbors;
static void solve(int idx){
    current=idx;Triple t=triples[idx];M occ;for(int s=0;s<3;s++){groups[s]=big[t[s]];occ=occ|groups[s];}
    cs.clear();int e=(keys-1)^key(occ);for(int k=e;;k=(k-1)&e){for(int j=off[k];j<off[k+1];j++)if(ten[j].dis(occ))cs.push_back(ten[j]);if(!k)break;}
    int len=cs.size();n10+=len;if(int(neighbors.size())<len)neighbors.resize(len);for(int i=0;i<len;i++)neighbors[i].clear();
    for(int i=0;i<len;i++){M a=cs[i];for(int j=i+1;j<len;j++)if(a.dis(cs[j]))neighbors[i].push_back(j);}
    for(int i=0;i<len;i++){groups[3]=cs[i];for(int j:neighbors[i]){n2++;groups[4]=cs[j];M o=occ|cs[i]|cs[j];for(int k:neighbors[j])if(cs[i].dis(cs[k])){n3++;groups[5]=cs[k];finish(o|cs[k]);}}}rows++;
}
int main(int argc,char**argv){try{
    if(argc<4)throw runtime_error("recover eleven.bin ten.bin probe|positive|START [STOP [STEP]]");big=load(argv[1],4030);enumerate();cerr<<"canonical="<<triples.size()<<" positive_case="<<positive<<'\n';string mode=argv[3];if(mode=="probe")return 0;
    int start,stop,step=1;if(mode=="positive"){start=positive;stop=start+1;}else {if(argc<5)throw runtime_error("specify STOP");start=stoi(mode);stop=stoi(argv[4]);if(argc>5)step=stoi(argv[5]);}if(start<0||stop<start||stop>int(triples.size())||step<=0)throw runtime_error("invalid shard");
    build(load(argv[2],11817176));auto begin=chrono::steady_clock::now();auto seconds=[&](){return chrono::duration<double>(chrono::steady_clock::now()-begin).count();};
    for(int i=start;i<stop;i+=step){solve(i);if(rows%5000==0)cerr<<"progress next="<<(i+step)<<" cases="<<rows<<" seconds="<<seconds()<<'\n';}cerr<<"complete start="<<start<<" stop="<<stop<<" step="<<step<<" cases="<<rows<<" tens="<<n10<<" pairs="<<n2<<" triples="<<n3<<" hits="<<hits<<" seconds="<<seconds()<<'\n';if(mode=="positive"&&!hits)throw runtime_error("positive control failed");return 0;
}catch(const exception& e){cerr<<"ERROR "<<e.what()<<'\n';return 2;}}
