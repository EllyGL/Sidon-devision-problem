// Independent checker for T2CUT001. No production search code or shared headers.
// g++ -std=c++17 -O3 -march=native check.cpp -o check
// check ten82.bin cases.tsv cuts.bin [--full-manifest]
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
using namespace std;using Word=uint64_t;using Wide=unsigned __int128;
static int bits(Word x){return __builtin_popcountll(x);}static int first(Word x){return __builtin_ctzll(x);}static void check(bool ok,string message){if(!ok)throw runtime_error(message);}static int bit(Wide x){return Word(x)?first(Word(x)):64+first(Word(x>>64));}
static Wide parse_points(const string &s){istringstream in(s);string a;Wide v=0;while(getline(in,a,',')){int p=stoi(a)-1;check(0<=p&&p<82&&!(v&(Wide(1)<<p)),"invalid point");v|=Wide(1)<<p;}return v;}
static bool differences(Wide m){bool seen[82]={};for(Wide a=m;a;a&=a-1){int p=bit(a);for(Wide b=a&(a-1);b;b&=b-1){int d=bit(b)-p;if(seen[d])return false;seen[d]=true;}}return true;}
static uint32_t edge24(Wide x){return uint32_t(x&4095)|(uint32_t(x>>70)<<12);}
struct InputRow{uint32_t low,mid,hi;Wide val()const{return Wide(low)|(Wide(mid)<<32)|(Wide(hi)<<64);}};
struct Index{
 unordered_map<uint32_t,vector<Word>> rows;
 explicit Index(string path){ifstream f(path,ios::binary|ios::ate);check(f&&f.tellg()==streampos(17249580*12),"catalog size");f.seekg(0);vector<InputRow> buf(65536);size_t total=0;while(f){f.read((char*)buf.data(),buf.size()*12);size_t n=f.gcount()/12;for(size_t i=0;i<n;i++){Wide r=buf[i].val();rows[edge24(r)].push_back(Word(r>>12)&((Word(1)<<58)-1));}total+=n;}check(total==17249580,"catalog incomplete");}
};
static Word uread(istream& f,int n){Word x=0;for(int i=0;i<n;i++){int c=f.get();check(c!=EOF,"truncated certificate");x|=Word(c)<<(i*8);}return x;}
struct Proof{int depth,type,limit;uint32_t count;array<Word,4> planes;};
struct Checker{
 vector<int> points;vector<Proof> proof;size_t pc=0;int levels;uint64_t tailNodes=0,exactLeaf=0;static constexpr Word all60=(Word(1)<<60)-1;
 vector<Word> roots(const Index &ix,Wide occ){Wide f=((Wide(1)<<82)-1)^occ;for(Wide t=f;t;t&=t-1)points.push_back(bit(t));check(points.size()==60,"bad remaining cardinality");array<array<Word,256>,11> table{};for(int i=0;i<60;i++)table[points[i]/8][1<<(points[i]%8)]=Word(1)<<i;for(auto &t:table)for(int j=1;j<256;j++)t[j]=t[j&-j]|t[j&(j-1)];const auto e=edge24(f);const auto occupied=Word(occ>>12)&((Word(1)<<58)-1);vector<Word> good;for(unsigned s=e;;s=(s-1)&e){auto it=ix.rows.find(s);if(it!=ix.rows.end())for(Word m:it->second){if(m&occupied)continue;Wide x=(Wide(s>>12)<<70)|(Wide(m)<<12)|(s&4095);Word compact=0;for(unsigned j=0;j<11;j++){compact|=table[j][uint8_t(x)];x>>=8;}good.push_back(compact);}if(!s)break;}sort(good.begin(),good.end());check(adjacent_find(good.begin(),good.end())==good.end(),"duplicate 10 ruler");return good;}
 Wide expand(Word v)const{Wide p=0;while(v){p|=Wide(1)<<points[first(v)];v&=v-1;}return p;}
 bool direct(Word free,int k,const vector<Word>& rows){++tailNodes;if(rows.size()<size_t(k))return false;
  if(k==2){Word p=free&-free;for(Word r:rows)if(r&p){exactLeaf++;Word mate=free^r;if(binary_search(rows.begin(),rows.end(),mate)){check(differences(expand(r))&&differences(expand(mate)),"bad catalog leaf");return true;}}return false;}
  array<int,60> degree{};for(Word row:rows)for(Word z=row;z;z&=z-1)degree[first(z)]++;int pivot=-1;for(Word z=free;z;z&=z-1){int p=first(z);if(pivot<0||degree[p]<degree[pivot])pivot=p;}if(!degree[pivot])return false;Word f=Word(1)<<pivot;vector<Word> next;next.reserve(rows.size());for(Word r:rows)if(r&f){next.clear();for(Word x:rows)if(!(x&r))next.push_back(x);if(direct(free^r,k-1,next))return true;}return false;
 }
 void verify(Word free,int k,const vector<Word>& rows){int dep=6-k;if(dep>=levels){auto order=rows;sort(order.begin(),order.end());check(!direct(free,k,order),"counterexample in independently explored leaf");return;}
  check(pc<proof.size(),"missing cut record");Proof r=proof[pc++];check(r.depth==dep,"cut record depth");if(r.type==3){check(rows.size()<size_t(k)&&!r.count,"invalid cardinality cut");return;}
  check(r.type>=0&&r.type<=2,"unknown cut");if(r.type==0)check(bits(r.planes[0])==1&&(free&r.planes[0])&&r.limit==0,"invalid required point");else{int sum=0;for(int i=0;i<(r.type==1?1:4);i++)sum+=(1<<i)*bits(free&r.planes[i]);check(r.limit==sum/k,"invalid price threshold");}
  vector<Word> eligible,others;for(Word x:rows){bool ok;if(!r.type)ok=bool(x&r.planes[0]);else{int price=0;for(int i=0;i<(r.type==1?1:4);i++)price+=(1<<i)*bits(x&r.planes[i]);ok=price<=r.limit;}if(ok)eligible.push_back(x);else others.push_back(x);}check(eligible.size()==r.count,"cut support count mismatch");vector<Word> next;next.reserve(rows.size());for(size_t j=0;j<eligible.size();j++){Word pick=eligible[j];next.clear();if(r.type==0){for(Word x:rows)if(!(x&pick))next.push_back(x);}else{for(size_t i=j+1;i<eligible.size();i++)if(!(eligible[i]&pick))next.push_back(eligible[i]);for(Word x:others)if(!(x&pick))next.push_back(x);}verify(free^pick,k-1,next);}
 }
};
int main(int argc,char**argv){try{check(argc>=4,"check ten82.bin cases.tsv cuts.bin [--full-manifest]");ifstream manifest(argv[2]);check(bool(manifest),"manifest open");unordered_map<string,Wide> cases;string line;while(getline(manifest,line)){if(line.empty()||line[0]=='#')continue;istringstream in(line);string name,n,profile,sets;getline(in,name,'\t');getline(in,n,'\t');getline(in,profile,'\t');getline(in,sets,'\t');check(n=="82"&&profile=="11,11,10,10,10,10,10,10","manifest profile");auto slash=sets.find('/');check(slash!=string::npos,"two groups required");Wide a=parse_points(sets.substr(0,slash)),b=parse_points(sets.substr(slash+1));check(!(a&b)&&bits(Word(a))+bits(Word(a>>64))==11&&bits(Word(b))+bits(Word(b>>64))==11&&differences(a)&&differences(b),"invalid 11 pair");check(cases.emplace(name,a|b).second,"duplicate manifest case");}Index ix(argv[1]);ifstream cert(argv[3],ios::binary);string magic(8,'\0');cert.read(&magic[0],8);check(magic=="T2CUT001","certificate header");unordered_set<string> seen;uint64_t ncuts=0,ntails=0,nleaves=0;auto t=chrono::steady_clock::now();while(cert.peek()!=EOF){size_t n=uread(cert,4);check(n>0&&n<256,"bad case name length");string name(n,'\0');cert.read(&name[0],n);check(cases.count(name)&&seen.insert(name).second,"unknown or duplicate proof case");Checker c;c.levels=uread(cert,4);auto records=uread(cert,4);check(c.levels>=1&&c.levels<=4&&records>0&&records<1000000000,"bad case header");c.proof.reserve(records);for(size_t i=0;i<records;i++){Proof p;p.depth=uread(cert,1);p.type=uread(cert,1);p.limit=uread(cert,2);p.count=uread(cert,4);for(auto& w:p.planes)w=uread(cert,8);c.proof.push_back(p);}auto rows=c.roots(ix,cases.at(name));c.verify(c.all60,6,rows);check(c.pc==c.proof.size(),"extra records");ncuts+=records;ntails+=c.tailNodes;nleaves+=c.exactLeaf;cout<<name<<" verified "<<records<<" cuts independent_nodes="<<c.tailNodes<<" leaves="<<c.exactLeaf<<'\n'<<flush;}if(argc>4&&string(argv[4])=="--full-manifest")check(seen.size()==cases.size(),"certificate does not cover entire input manifest");cout<<"CHECKED cases="<<seen.size()<<" cuts="<<ncuts<<" independent_nodes="<<ntails<<" leaves="<<nleaves<<" seconds="<<chrono::duration<double>(chrono::steady_clock::now()-t).count()<<'\n';return 0;}catch(const exception& e){cerr<<"INVALID: "<<e.what()<<'\n';return 2;}}
