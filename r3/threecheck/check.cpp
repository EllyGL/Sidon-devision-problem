// Independent [82] 11^3 10^4 9 exhaustion. C++17, one worker per process.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
#if defined(__linux__)
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace {
using U=uint64_t;
using Key=uint32_t;
using Clock=std::chrono::steady_clock;
constexpr Key left=(1u<<15)-1, high=(1u<<18)-1;
constexpr U n10=17249580,n11=8214, ordinals=6769011;
constexpr char magic[]="S3PAIR15";
void need(bool ok,const char* what) {if(!ok)throw std::runtime_error(what);}
void need(bool ok,const std::string& what) {if(!ok)throw std::runtime_error(what);}
int pop(U x) {return __builtin_popcountll(x);}
unsigned take(U& x) {unsigned p=__builtin_ctzll(x);x&=x-1;return p;}
double sec(Clock::time_point t) {return std::chrono::duration<double>(Clock::now()-t).count();}
U number(const std::string& s) {
    need(!s.empty() && s.find_first_not_of("0123456789")==std::string::npos,"expected unsigned integer");
    return std::stoull(s);
}
U dec(const unsigned char* p,int bytes) {
    U x=0;
    for(int i=0;i<bytes;++i)x|=U(p[i])<<(8*i);
    return x;
}
void enc(std::ostream& f,U n,int bytes) {
    for(int i=0;i<bytes;++i)f.put(char(n>>(8*i)));
}
bool little() {const uint16_t v=1;return *reinterpret_cast<const unsigned char*>(&v)==1;}
struct Mask {
    U lo=0;
    Key hi=0;
    bool operator==(Mask b)const{return lo==b.lo && hi==b.hi;}
};
Mask add(Mask a,Mask b) {return {a.lo|b.lo,a.hi|b.hi};}
bool disjoint(Mask a,Mask b) {return !((a.lo&b.lo)|(a.hi&b.hi));}
Mask rest(Mask occupied) {return {~occupied.lo,high^occupied.hi};}
struct Hash {size_t operator()(Mask a)const{return size_t((a.lo^(a.lo>>31))+(U(a.hi)*0x9e3779b97f4a7c15ULL));}};
Key edge(Mask a){return Key(a.lo&left)|((a.hi>>3)<<15);}
U center(Mask a){return (a.lo>>15)|(U(a.hi&7)<<49);}
Mask restore(Key e,U m){return {(m<<15)|(e&left),Key((m>>49)|((e>>15)<<3))};}
void put(Mask& a,unsigned x){if(x<64)a.lo|=U{1}<<x;else a.hi|=1u<<(x-64);}
std::vector<unsigned> coords(Mask a) {
    std::vector<unsigned> v;
    U hi=a.hi;
    while(a.lo)v.push_back(take(a.lo));
    while(hi)v.push_back(64+take(hi));
    return v;
}
bool pair_sums(Mask a) {
    // Literal unordered sums, including the diagonal; independent of
    // production's rolling positive-difference test.
    bool seen[163]={};
    unsigned points[82], n=0;
    U hi=a.hi;
    while(a.lo)points[n++]=take(a.lo);
    while(hi)points[n++]=64+take(hi);
    for(unsigned i=0;i<n;++i)for(unsigned j=0;j<=i;++j) {
        const unsigned s=points[i]+points[j];
        if(seen[s])return false;
        seen[s]=true;
    }
    return true;
}
class Bytes {
#if defined(__linux__)
    void* mapping=MAP_FAILED;
#else
    std::vector<unsigned char> storage;
#endif
public:
    const unsigned char* data=nullptr;
    size_t length=0;
    explicit Bytes(const std::string& path) {
        length=std::filesystem::file_size(path);
        need(length>0,"empty input: "+path);
#if defined(__linux__)
        const int fd=open(path.c_str(),O_RDONLY);
        need(fd>=0,"cannot open: "+path);
        mapping=mmap(nullptr,length,PROT_READ,MAP_SHARED,fd,0);
        close(fd);
        need(mapping!=MAP_FAILED,"cannot map: "+path);
        data=static_cast<const unsigned char*>(mapping);
#else
        std::ifstream f(path,std::ios::binary);
        storage.resize(length);
        f.read(reinterpret_cast<char*>(storage.data()),length);
        need(bool(f),"cannot read: "+path);
        data=storage.data();
#endif
    }
    Bytes(const Bytes&)=delete;
    Bytes& operator=(const Bytes&)=delete;
    ~Bytes(){
#if defined(__linux__)
        if(mapping!=MAP_FAILED)munmap(mapping,length);
#endif
    }
};
Mask raw(const Bytes& b,size_t i){const auto* p=b.data+12*i;return {dec(p,8),Key(dec(p+8,4))};}
struct Span{uint32_t off=0,count=0;};
void build(const std::string& input,const std::string& output) {
    const auto start=Clock::now();
    need(!std::filesystem::exists(output)&&!std::filesystem::exists(output+".tmp"),"fresh index path required");
    const Bytes ten(input);need(ten.length==n10*12,"unexpected size of ten catalog");
    std::unordered_map<Key,Span> bins;
    for(U i=0;i<n10;++i) {
        Mask m=raw(ten,i);
        need(!(m.hi&~high)&&pop(m.lo)+pop(m.hi)==10&&edge(m),"invalid ten catalog mask or empty key");
        ++bins[edge(m)].count;
    }
    std::vector<Key> keys;
    for(const auto& item:bins)keys.push_back(item.first);
    std::sort(keys.begin(),keys.end());
    uint32_t off=0;
    for(Key k:keys){auto& b=bins[k];b.off=off;off+=b.count;b.count=0;}
    std::vector<U> values(n10);
    for(U i=0;i<n10;++i) {
        Mask m=raw(ten,i);auto& b=bins[edge(m)];values[b.off+b.count++]=center(m);
    }
    std::ofstream f(output+".tmp",std::ios::binary);
    need(bool(f),"cannot write index");
    f.write(magic,8);enc(f,keys.size(),4);enc(f,n10,4);
    for(Key k:keys) {
        auto b=bins.at(k);
        auto first=values.begin()+b.off,last=first+b.count;
        std::sort(first,last);
        need(std::adjacent_find(first,last)==last,"duplicate ten row");
        enc(f,k,4);enc(f,b.off,4);enc(f,b.count,4);
    }
    if(little())f.write(reinterpret_cast<const char*>(values.data()),8*values.size());
    else for(U value:values)enc(f,value,8);
    f.close();need(bool(f),"index write failed");
    std::filesystem::rename(output+".tmp",output);
    std::cout<<"indexed="<<n10<<" buckets="<<keys.size()<<" seconds="<<sec(start)<<'\n';
}
struct Group{Key key;std::vector<U> middle;};
class Index {
    Bytes file;
    std::unordered_map<Key,Span> buckets;
    const unsigned char* values=nullptr;
public:
    explicit Index(const std::string& path):file(path) {
        need(file.length>=16&&!std::memcmp(file.data,magic,8),"unknown index format");
        const U n=dec(file.data+8,4);
        need(n>0&&n<=n10&&dec(file.data+12,4)==n10&&file.length==16+12*n+8*n10,"bad index size");
        buckets.reserve(n);
        U end=0;
        for(U i=0;i<n;++i) {
            const auto* b=file.data+16+12*i;
            Key k=Key(dec(b,4));Span s{uint32_t(dec(b+4,4)),uint32_t(dec(b+8,4))};
            need(k>0&&k<(1u<<30)&&s.off==end&&s.count>0&&s.count<=n10-end&&buckets.emplace(k,s).second,"bad bucket record");
            end+=s.count;
        }
        need(end==n10,"bad index coverage");
        values=file.data+16+12*n;
    }
    U compatible(Mask free,std::vector<Group>& groups)const {
        groups.clear();
        U count=0;
        const Key allowed=edge(free);const U excluded=~center(free);
        for(Key sub=allowed;sub;sub=(sub-1)&allowed) {
            auto it=buckets.find(sub);
            if(it==buckets.end())continue;
            const auto s=it->second;
            Group g{sub,{}};
            for(U j=s.off;j<U(s.off)+s.count;++j) {
                const U m=dec(values+8*j,8);
                if(!(m&excluded))g.middle.push_back(m);
            }
            if(!g.middle.empty()){count+=g.middle.size();groups.push_back(std::move(g));}
        }
        return count;
    }
};

struct Count{U root=0, edges=0, cliques=0, tails=0, valid=0;};
struct Joined{U mask,a,b;};
struct Answer{std::array<Mask,5> groups{};};
class Check {
    std::vector<U> graph;
    size_t words=0;
    std::vector<Joined> pair_left,pair_right;
    std::vector<U> common;
    std::vector<int> marked;
    std::array<Key,30> keys{};
    std::vector<Key> compact;
    bool found_pair(const Group& a,const Group& b)const {
        for(U x:a.middle)for(U y:b.middle)if(!(x&y))return true;
        return false;
    }
    void add_pair(size_t i,size_t j) {
        graph[i*words+j/64]|=U{1}<<(j%64);++stats.edges;
    }
    void assemble(const Group& a,const Group& b,std::vector<Joined>& out) {
        out.clear();
        for(U x:a.middle)for(U y:b.middle)if(!(x&y))out.push_back({x|y,x,y});
    }
    void join(size_t a,size_t b,size_t c,size_t d,Mask free) {
        ++stats.cliques;
        std::array<size_t,4> best{a,b,c,d};
        auto score=[&](size_t i,size_t j,size_t k,size_t l) {
            return U(groups[i].middle.size())*groups[j].middle.size()+U(groups[k].middle.size())*groups[l].middle.size();
        };
        U cost=score(a,b,c,d);
        if(score(a,c,b,d)<cost){cost=score(a,c,b,d);best={a,c,b,d};}
        if(score(a,d,b,c)<cost)best={a,d,b,c};
        const auto &A=groups[best[0]], &B=groups[best[1]], &C=groups[best[2]], &D=groups[best[3]];
        assemble(A,B,pair_left);assemble(C,D,pair_right);
        const Key side=edge(free)^(A.key|B.key|C.key|D.key);
        const U middle=center(free);
        for(auto x:pair_left)for(auto y:pair_right)if(!(x.mask&y.mask)) {
            ++stats.tails;
            const Mask tail=restore(side,middle^(x.mask|y.mask));
            if(pair_sums(tail)) {
                ++stats.valid;
                answer.groups={restore(A.key,x.a),restore(B.key,x.b),restore(C.key,y.a),restore(D.key,y.b),tail};
            }
        }
    }
    void make_graph(Key available) {
        const size_t n=groups.size();words=(n+63)/64;
        graph.assign(n*words,0);common.resize(words);
        unsigned positions=0;
        for(U a=available;a;)keys[positions++]=1u<<take(a);
        compact.resize(n);
        const size_t masks=size_t{1}<<positions;
        // Dense lookup is only worthwhile when it is comparable to the graph.
        const bool use_subsets=masks<=n*256;
        if(use_subsets) {
            marked.assign(masks,-1);
            for(size_t i=0;i<n;++i) {
                Key c=0;
                for(unsigned j=0;j<positions;++j)if(groups[i].key&keys[j])c|=1u<<j;
                compact[i]=c;marked[c]=int(i);
            }
        }
        for(size_t i=0;i<n;++i) {
            if(use_subsets) {
                const Key vacant=Key(masks-1)^compact[i];
                const unsigned options=1u<<pop(vacant);
                if(options<n-i-1) {
                    for(Key k=vacant;k;k=(k-1)&vacant) {
                        int j=marked[k];
                        if(j>int(i)&&found_pair(groups[i],groups[j]))add_pair(i,j);
                    }
                    continue;
                }
            }
            for(size_t j=i+1;j<n;++j)if(!(groups[i].key&groups[j].key)&&found_pair(groups[i],groups[j]))add_pair(i,j);
        }
    }
public:
    std::vector<Group> groups;
    Count stats;
    Answer answer;
    void solve(Mask free) {
        if(groups.size()<4 || pop(edge(free))<4)return;
        // Orient the realized pair graph by group index. Its 4-cliques
        // contain every possible solution; pair joins check the actual rows.
        std::sort(groups.begin(),groups.end(),[](const Group& a,const Group& b){return a.middle.size()<b.middle.size()||(a.middle.size()==b.middle.size()&&a.key<b.key);});
        make_graph(edge(free));
        for(size_t a=0;a<groups.size();++a) {
            const U* na=graph.data()+a*words;
            for(size_t w=a/64;w<words;++w)for(U js=na[w];js;) {
                const size_t b=64*w+take(js);
                const U* nb=graph.data()+b*words;
                for(size_t s=b/64;s<words;++s)common[s]=na[s]&nb[s];
                for(size_t s=b/64;s<words;++s)for(U ks=common[s];ks;) {
                    const size_t c=64*s+take(ks);
                    const U* nc=graph.data()+c*words;
                    for(size_t z=s;z<words;++z)for(U ls=common[z]&nc[z];ls;)join(a,b,c,64*z+take(ls),free);
                }
            }
        }
    }
};

std::vector<std::string> split(const std::string& line,char delim) {
    std::vector<std::string> v;
    for(size_t a=0;;) {
        size_t b=line.find(delim,a);v.push_back(line.substr(a,b-a));
        if(b==std::string::npos)return v;
        a=b+1;
    }
}
using Triple=std::array<unsigned,3>;
class Large {
    std::unordered_map<Mask,unsigned,Hash> ids;
public:
    std::vector<Mask> rows;
    explicit Large(const std::string& file) {
        const Bytes b(file);need(b.length==12*n11,"unexpected eleven catalog size");
        for(U i=0;i<n11;++i) {
            const Mask m=raw(b,i);
            need(!(m.hi&~high)&&pop(m.lo)+pop(m.hi)==11&&pair_sums(m)&&ids.emplace(m,unsigned(i)).second,"invalid eleven catalog");
            rows.push_back(m);
        }
    }
    Triple manifest(const std::string& line)const {
        const auto f=split(line,'\t');
        need(f.size()==5&&f[1]=="82"&&f[2]=="11,11,11,10,10,10,10,9"&&(f[4]=="0"||f[4]=="1"),"bad Atlas triple row");
        const auto g=split(f[3],'/');need(g.size()==3,"expected three groups");
        Triple t{};
        for(int i=0;i<3;++i) {
            const auto p=split(g[i],',');need(p.size()==11,"expected eleven points");
            Mask m{};
            for(const auto& s:p){const U x=number(s);need(x>=1&&x<=82,"out of range point");put(m,unsigned(x-1));}
            t[i]=ids.at(m);
        }
        std::sort(t.begin(),t.end());return t;
    }
    Mask free(Triple ids)const {
        need(ids[0]<ids[1]&&ids[1]<ids[2]&&ids[2]<rows.size(),"invalid triple IDs");
        Mask used{};
        for(auto i:ids){need(disjoint(used,rows[i]),"overlapping eleven classes");used=add(used,rows[i]);}
        return rest(used);
    }
};
void witness(const std::string& path,const Large& large,Triple t,const Answer& ans) {
    std::array<Mask,8> g{};
    for(size_t i=0;i<3;++i)g[i]=large.rows[t[i]];
    std::copy(ans.groups.begin(),ans.groups.end(),g.begin()+3);
    Mask used{};
    for(size_t i=0;i<g.size();++i) {
        const auto m=g[i];
        need(disjoint(used,m)&&size_t(pop(m.lo)+pop(m.hi))==(i<3?11:i<7?10:9)&&pair_sums(m),"invalid output witness");
        used=add(used,m);
    }
    need(used==Mask{~U{0},high},"witness fails full coverage");
    std::ofstream f(path+".tmp");need(bool(f),"cannot write witness");f<<'[';
    for(size_t j=0;j<g.size();++j) {
        if(j)f<<',';
        f<<'[';bool comma=false;
        for(auto x:coords(g[j])){if(comma)f<<',';f<<x+1;comma=true;}
        f<<']';
    }
    f<<"]\n";f.close();need(bool(f),"cannot persist witness");
    std::filesystem::rename(path+".tmp",path);
}
int run(bool from_map,const std::string& index,const std::string& large_path,const std::string& input,
        U first,U stop,U step,const std::string& output,const std::string& result) {
    need(step>0&&step<=ordinals&&first<stop&&stop<=ordinals,"bad ordinal interval/stride");
    need(!std::filesystem::exists(output)&&!std::filesystem::exists(result)&&!std::filesystem::exists(result+".tmp"),"fresh outputs required");
    const auto started=Clock::now();
    Index ix(index);Large large(large_path);Check check;
    std::ofstream log(output);need(bool(log),"cannot open output");
    const double prep=sec(started);
    log<<"# threecheck-v1 source="<<(from_map?"map":"manifest")<<" first="<<first<<" stop="<<stop<<" step="<<step<<" endpoint=0\n";
    log<<"ordinal\ti\tj\tk\tstatus\troot_tens\tpair_edges\trealized_cliques\tcandidate_tails\tvalid_tails\tseconds\n";
    U n=0, roots=0, tails=0, valid=0, actual_stop=stop;
    auto visit=[&](U ordinal,Triple ids) {
        const auto begin=Clock::now();
        const auto free=large.free(ids);
        check.stats={};check.stats.root=ix.compatible(free,check.groups);
        check.solve(free);
        const auto s=check.stats;
        if(s.valid&&!valid)witness(result,large,ids,check.answer);
        ++n;roots+=s.root;tails+=s.tails;valid+=s.valid;
        log<<ordinal<<'\t'<<ids[0]<<'\t'<<ids[1]<<'\t'<<ids[2]<<'\t'<<(s.valid?"witness":"exhausted")
           <<'\t'<<s.root<<'\t'<<s.edges<<'\t'<<s.cliques<<'\t'<<s.tails<<'\t'<<s.valid<<'\t'<<std::fixed<<std::setprecision(6)<<sec(begin)<<'\n';
        if(n%128==0||s.valid){log.flush();need(bool(log),"log write failed");}
    };
    if(from_map) {
        const Bytes map(input);need(map.length==ordinals*6,"wrong ordinal map size");
        for(U i=first;i<stop;i+=step) {
            const auto* p=map.data+6*i;
            visit(i,Triple{unsigned(dec(p,2)),unsigned(dec(p+2,2)),unsigned(dec(p+4,2))});
        }
        need(n==1+(stop-first-1)/step,"range coverage mismatch");
    } else {
        std::ifstream f(input);need(bool(f),"cannot read manifest");
        std::string line;U i=0;
        while(std::getline(f,line)) {
            if(!line.empty()&&line.back()=='\r')line.pop_back();
            if(line.empty()||line.front()=='#')continue;
            visit(i++,large.manifest(line));
        }
        need(f.eof()&&n>0,"manifest read failed or empty");actual_stop=i;
    }
    log<<"# COMPLETE done="<<n<<" stop="<<actual_stop<<" root_tens="<<roots<<" candidate_tails="<<tails
       <<" valid_tails="<<valid<<" index_s="<<prep<<" elapsed_s="<<sec(started)<<'\n';
    log.close();need(bool(log),"cannot flush results");
    std::cout<<"done="<<n<<" root_tens="<<roots<<" candidate_tails="<<tails<<" valid_tails="<<valid
             <<" index_s="<<prep<<" elapsed_s="<<sec(started)<<'\n';
    return 0;
}

void selftest() {
    // Exhaustively compare bucket matching against elementary row quartets.
    // Width 2 deliberately gives many solutions and repeated pair unions.
    // Masks are placed across both 64-bit words, including the high edges.
    const std::array<unsigned,12> p={0,1,4,13,14,20,42,62,63,68,73,81};
    Mask free{};for(auto x:p)put(free,x);
    U cases=0,zero=0,positive=0;
    for(unsigned sample=0;sample<400;++sample) {
        std::vector<Mask> rows;
        std::unordered_map<Key,std::vector<U>> buckets;
        uint32_t state=sample+35710;
        for(size_t i=0;i<p.size();++i)for(size_t j=i+1;j<p.size();++j) {
            state=1664525u*state+1013904223u;
            if((state>>24)>=15+(sample%140)||rows.size()>=23)continue;
            Mask r{};put(r,p[i]);put(r,p[j]);
            if(!edge(r))continue;
            rows.push_back(r);buckets[edge(r)].push_back(center(r));
        }
        Check c;
        for(auto& q:buckets)c.groups.push_back({q.first,std::move(q.second)});
        c.solve(free);
        Count ref;
        for(size_t a=0;a<rows.size();++a)for(size_t b=a+1;b<rows.size();++b) {
            if(!disjoint(rows[a],rows[b]))continue;
            Mask ab=add(rows[a],rows[b]);
            for(size_t k=b+1;k<rows.size();++k) {
                if(!disjoint(ab,rows[k]))continue;
                Mask abc=add(ab,rows[k]);
                for(size_t d=k+1;d<rows.size();++d)if(disjoint(abc,rows[d])) {
                    ++ref.tails;Mask used=add(abc,rows[d]);
                    // Independent seen-sum ordering via sorted sums.
                    std::vector<unsigned> sums;
                    auto tail=coords(Mask{free.lo^used.lo,free.hi^used.hi});
                    for(size_t i=0;i<tail.size();++i)for(size_t j=i;j<tail.size();++j)sums.push_back(tail[i]+tail[j]);
                    std::sort(sums.begin(),sums.end());
                    ref.valid+=std::adjacent_find(sums.begin(),sums.end())==sums.end();
                }
            }
        }
        need(ref.tails==c.stats.tails&&ref.valid==c.stats.valid,"differential quartet mismatch");
        ++cases;zero+=!ref.tails;positive+=ref.valid>0;
    }
    need(zero>0&&positive>0,"missing positive/zero-tail controls");
    const std::array<std::vector<unsigned>,5> full={{
        {2,26,27,29,35,47,58,63,73,77}, {4,14,18,21,33,34,39,61,70,72},
        {6,17,19,31,49,52,53,59,68,76}, {1,3,12,28,38,43,46,60,66,67},
        {10,24,32,41,44,45,51,69,74}}};
    Mask free49{};
    Check exact;
    for(size_t g=0;g<full.size();++g) {
        Mask m{};for(auto x:full[g])put(m,x-1);
        need(pair_sums(m)&&disjoint(m,free49),"bad 49-point control");
        free49=add(free49,m);
        if(g<4)exact.groups.push_back({edge(m),{center(m)}});
    }
    exact.solve(free49);
    need(exact.stats.tails==1&&exact.stats.valid==1,"failed 49-point positive control");
    exact.stats={};exact.groups.pop_back();exact.solve(free49);
    need(!exact.stats.tails&&!exact.stats.valid,"failed missing-row negative control");
    std::cout<<"selftest=PASS cases="<<cases<<" zero_tails="<<zero<<" valid_tail_cases="<<positive
             <<" exact49=PASS\n";
}
} // namespace
int main(int argc,char** argv) {
    try {
        if(argc==2&&std::string(argv[1])=="--selftest"){selftest();return 0;}
        if(argc==4&&std::string(argv[1])=="build"){build(argv[2],argv[3]);return 0;}
        if(argc==7&&std::string(argv[1])=="manifest")return run(false,argv[2],argv[3],argv[4],0,ordinals,1,argv[5],argv[6]);
        if(argc==10&&std::string(argv[1])=="map")return run(true,argv[2],argv[3],argv[4],number(argv[5]),number(argv[6]),number(argv[7]),argv[8],argv[9]);
        std::cerr<<"threecheck --selftest\nthreecheck build ten82.bin fresh-index.bin\n"
                 <<"threecheck manifest index.bin r82.bin atlas.tsv fresh-results.tsv fresh-witness.json\n"
                 <<"threecheck map index.bin r82.bin ordinal.bin FIRST STOP STRIDE fresh-results.tsv fresh-witness.json\n";
        return 2;
    } catch(const std::exception& e){std::cerr<<"error: "<<e.what()<<'\n';return 2;}
}
