// Independent ordinal catalogue: bitset adjacency/intersection, direct sum tests.
// No sources shared with the production solver. Output is 6 bytes per ordinal.
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <stdexcept>
#include <stdexcept>
#include <string>
#include <vector>
using U=uint64_t; using V=uint32_t; using ID=uint16_t; using M=std::pair<U,V>;
static void check(bool ok,const char*s){if(!ok)throw std::runtime_error(s);}
int main(int argc,char**a){try{check(argc==3,"triple_map r82.bin fresh-ordinal.bin");ID t=1;check(*(unsigned char*)&t==1,"requires little endian");if(FILE*old=fopen(a[2],"rb")){fclose(old);throw std::runtime_error("output exists");}FILE*f=fopen(a[1],"rb");check(f,"input");std::vector<M> v;std::vector<std::array<int,11>> sets;std::map<std::array<int,11>,int> lookup;
 while(true){U lo;V hi;size_t z=fread(&lo,1,8,f);if(z==0){check(feof(f)&&!ferror(f),"read");break;}check(z==8&&fread(&hi,1,4,f)==4&&!(hi>>18),"input record");std::array<int,11> s;int p=0;for(int x=1;x<=82;++x)if((x<=64?(lo>>(x-1)):(hi>>(x-65)))&1){check(p<11,"size");s[p++]=x;}check(p==11,"size");bool sums[165]={};for(int x:s)for(int y:s)if(x<=y){check(!sums[x+y],"not Sidon");sums[x+y]=true;}check(lookup.emplace(s,(int)v.size()).second,"duplicate");v.emplace_back(lo,hi);sets.push_back(s);}fclose(f);int n=(int)v.size(),W=(n+63)/64;check(n==8214,"input size");std::vector<int> flip(n);for(int i=0;i<n;++i){auto r=sets[i];for(int k=0;k<11;k++)r[k]=83-sets[i][10-k];flip[i]=lookup.at(r);}std::vector<U> graph(n*W);for(int i=0;i<n;++i)for(int j=i+1;j<n;++j)if(!(v[i].first&v[j].first)&&!(v[i].second&v[j].second))graph[i*W+(j>>6)]|=U(1)<<(j&63);
 FILE*out=fopen(a[2],"wb");check(out,"output");U count=0,all=0,tied=0;for(int i=0;i<n;i++)for(int u=i/64;u<W;u++)for(U js=graph[i*W+u];js;js&=js-1){int j=u*64+__builtin_ctzll(js);for(int w=j/64;w<W;w++)for(U ks=graph[i*W+w]&graph[j*W+w];ks;ks&=ks-1){int k=w*64+__builtin_ctzll(ks);++all;int a=flip[i],b=flip[j],c=flip[k];int fmin=std::min(a,std::min(b,c)),fmax=std::max(a,std::max(b,c)),fmid=a+b+c-fmin-fmax;if(i>fmin||(i==fmin&&(j>fmid||(j==fmid&&k>fmax))))continue;tied+=(i==fmin&&j==fmid&&k==fmax);ID ids[3]={(ID)i,(ID)j,(ID)k};check(fwrite(ids,2,3,out)==3,"write");count++;}}
 check(fclose(out)==0,"flush");check(count*2==all+tied&&count==6769011&&all==13538022,"orbit census");printf("PASS raw=%llu ordinals=%llu fixed=%llu\n",(unsigned long long)all,(unsigned long long)count,(unsigned long long)tied);return 0;}catch(const std::exception&e){fprintf(stderr,"Error: %s\n",e.what());return 2;}}
