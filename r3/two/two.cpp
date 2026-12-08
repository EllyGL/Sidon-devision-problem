// Exact completion of two fixed 11-point Sidon classes in [82].
// Linux C++17, one search thread. See README.md for file formats.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
#if defined(__linux__)
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace {
using Word = uint64_t;
using Clock = std::chrono::steady_clock;
constexpr size_t catalog_size = 17249580;
constexpr Word all60 = (Word{1} << 60) - 1;
constexpr uint32_t hi82 = (1u << 18) - 1;
constexpr char magic[8] = {'S','I','D','2','I','D','X','1'};
struct Mask { Word lo = 0; uint32_t hi = 0; };
struct Span { uint32_t key, offset, length; };
struct Stop {};
int pop(Word x) {return __builtin_popcountll(x);}
int low(Word x) {return __builtin_ctzll(x);}
int take(Word& x) {int v = low(x); x &= x-1; return v;}
double seconds(Clock::time_point start) {
    return std::chrono::duration<double>(Clock::now()-start).count();
}
void require(bool test, const char* reason) {if (!test) throw std::runtime_error(reason);}
std::vector<std::string> split(const std::string& s, char sep) {
    std::vector<std::string> out;
    size_t pos = 0;
    for (;;) {
        size_t next = s.find(sep, pos);
        out.push_back(s.substr(pos, next-pos));
        if (next == std::string::npos) return out;
        pos = next + 1;
    }
}
Word integer(const std::string& s) {
    size_t end = 0;
    require(!s.empty() && s.find_first_not_of("0123456789") == std::string::npos, "expected unsigned integer");
    Word n = std::stoull(s, &end);
    require(end == s.size(), "invalid integer");
    return n;
}
std::vector<int> points(Mask m) {
    std::vector<int> p;
    Word hi = m.hi;
    while (m.lo) p.push_back(take(m.lo));
    while (hi) p.push_back(64 + take(hi));
    return p;
}
bool sidon_sums(const std::vector<int>& p) {
    bool seen[163] = {};
    for (size_t i=0; i<p.size(); ++i) for (size_t j=0; j<=i; ++j) {
        int sum = p[i]+p[j];
        if (seen[sum]) return false;
        seen[sum] = true;
    }
    return true;
}
Word read_le(const unsigned char* p, int bytes) {
    Word out = 0;
    for (int i=0; i<bytes; ++i) out |= Word{p[i]} << (8*i);
    return out;
}
void put_le(std::ostream& out, Word v, int count) {
    for (int i=0; i<count; ++i) out.put(static_cast<char>(v >> (8*i)));
}
uint32_t edge(Mask m) {return static_cast<uint32_t>(m.lo & 16383) | ((m.hi >> 4) << 14);}

void build(const std::string& input, const std::string& output) {
    const auto started = Clock::now();
    require(!std::filesystem::exists(output) && !std::filesystem::exists(output+".tmp"), "use a fresh index path");
    require(std::filesystem::file_size(input)==12*catalog_size, "unexpected size for [82] ten catalog");
    std::ifstream source(input, std::ios::binary);
    require(bool(source), "cannot open ten catalog");
    std::vector<unsigned char> raw(12*catalog_size);
    source.read(reinterpret_cast<char*>(raw.data()), raw.size());
    require(bool(source), "cannot read full ten catalog");
    auto get = [&](size_t i) {
        const auto* p = &raw[12*i];
        return Mask{read_le(p,8), static_cast<uint32_t>(read_le(p+8,4))};
    };
    std::unordered_map<uint32_t,uint32_t> bins;
    bins.reserve(180000);
    for (size_t i=0; i<catalog_size; ++i) {
        Mask m = get(i);
        require((m.hi & ~hi82)==0 && pop(m.lo)+pop(m.hi)==10, "invalid 10-row mask");
        ++bins[edge(m)];
    }
    std::vector<Span> spans;
    spans.reserve(bins.size());
    for (auto x : bins) spans.push_back({x.first,0,x.second});
    std::sort(spans.begin(), spans.end(), [](Span a, Span b) {return a.key < b.key;});
    uint32_t offset = 0;
    for (auto& s : spans) {s.offset = offset; bins[s.key] = offset; offset += s.length;}
    // The edge key supplies 28 of the 82 bits. Store the 54-bit interior only.
    std::vector<Word> packed(catalog_size);
    for (size_t i=0; i<catalog_size; ++i) {
        Mask m = get(i);
        packed[bins[edge(m)]++] = (m.lo >> 14) | (Word{m.hi & 15} << 50);
    }
    for (const auto& s : spans) {
        auto start = packed.begin() + s.offset;
        auto end = start + s.length;
        std::sort(start,end);
        require(std::adjacent_find(start,end)==end, "duplicate 10-row in catalog");
    }
    std::ofstream out(output+".tmp",std::ios::binary);
    require(bool(out), "cannot create index");
    out.write(magic,8);
    put_le(out,spans.size(),4);
    put_le(out,catalog_size,4);
    for (Span s : spans) {
        put_le(out,s.key,4); put_le(out,s.offset,4); put_le(out,s.length,4);
    }
    const uint16_t one=1;
    if (*reinterpret_cast<const unsigned char*>(&one)==1) {
        out.write(reinterpret_cast<const char*>(packed.data()),8*packed.size());
    } else {
        for (Word row : packed) put_le(out,row,8);
    }
    out.close();
    require(bool(out), "index write failed");
    std::filesystem::rename(output+".tmp",output);
    std::cout << "catalog_rows=" << catalog_size << " buckets=" << spans.size()
              << " index_s=" << seconds(started) << '\n';
}

struct Case {
    std::string id;
    std::array<std::vector<int>,2> fixed;
    std::array<int,60> point{};
    Mask used;
    explicit Case(const std::string& line) {
        auto fields = split(line,'\t');
        require(fields.size()==5 && !fields[0].empty() && fields[1]=="82" &&
                fields[2]=="11,11,10,10,10,10,10,10" && fields[4]=="0", "not an Atlas two-class case");
        id = fields[0];
        auto groups = split(fields[3],'/');
        require(groups.size()==2, "need two fixed 11-classes");
        std::array<bool,82> seen{};
        for (int g=0; g<2; ++g) {
            auto nums = split(groups[g],',');
            require(nums.size()==11, "bad fixed class size");
            for (const auto& num : nums) {
                Word v = integer(num);
                require(v>=1 && v<=82 && !seen[v-1], "repeated or out of range fixed point");
                --v; seen[v]=true;
                fixed[g].push_back(int(v));
                if (v<64) used.lo |= Word{1} << v; else used.hi |= 1u << (v-64);
            }
            std::sort(fixed[g].begin(),fixed[g].end());
            require(sidon_sums(fixed[g]), "fixed class has repeated sums");
        }
        size_t index = 0;
        for (int v=0; v<82; ++v) if (!seen[v]) point[index++] = v;
    }
};
struct Stats {
    Word nodes=0, compares=0, index_tests=0, leaves=0, zero=0, dense=0;
    std::array<Word,7> levels{}, comparisons{}, bitmaps{};
    Word prezero=0;
};
class Index {
    std::unordered_map<uint32_t,Span> bins;
    std::vector<Word> rows;
#if defined(__linux__)
    struct Mapping {
        void* data=MAP_FAILED;
        size_t size=0;
        ~Mapping() {if(data!=MAP_FAILED) munmap(data,size);}
    } mapping;
    const unsigned char* mapped_rows=nullptr;
#endif
    Word row_at(size_t i) const {
#if defined(__linux__)
        if (mapped_rows) return read_le(mapped_rows+8*i,8);
#endif
        return rows[i];
    }
public:
    explicit Index(const std::string& filename) {
        std::ifstream in(filename,std::ios::binary);
        unsigned char header[16];
        in.read(reinterpret_cast<char*>(header),16);
        require(bool(in) && std::memcmp(header,magic,8)==0,"bad index header");
        const size_t count=read_le(header+8,4), nr=read_le(header+12,4);
        require(nr==catalog_size && count>0 && count<=nr &&
                std::filesystem::file_size(filename)==16+12*count+8*nr, "bad index length");
        bins.reserve(count);
        uint32_t expected=0;
        for (size_t i=0; i<count; ++i) {
            unsigned char b[12];
            in.read(reinterpret_cast<char*>(b),12);
            require(bool(in),"truncated index bucket");
            Span s{uint32_t(read_le(b,4)),uint32_t(read_le(b+4,4)),uint32_t(read_le(b+8,4))};
            require(s.offset==expected && s.length>0 && s.length<=nr-expected &&
                    s.key<(1u<<28) && bins.emplace(s.key,s).second,"bad index bucket");
            expected += s.length;
        }
        require(expected==nr,"bad index row count");
#if defined(__linux__)
        const int fd=open(filename.c_str(),O_RDONLY);
        require(fd>=0,"cannot open index for mapping");
        mapping.size=16+12*count+8*nr;
        mapping.data=mmap(nullptr,mapping.size,PROT_READ,MAP_SHARED,fd,0);
        close(fd);
        require(mapping.data!=MAP_FAILED,"cannot map index rows");
        mapped_rows=static_cast<const unsigned char*>(mapping.data)+16+12*count;
#else
        rows.resize(nr);
        const uint16_t one=1;
        if (*reinterpret_cast<const unsigned char*>(&one)==1) {
            in.read(reinterpret_cast<char*>(rows.data()),8*nr);
        } else {
            for (auto& row : rows) {
                unsigned char b[8]{};
                in.read(reinterpret_cast<char*>(b),8);
                row=read_le(b,8);
            }
        }
        require(bool(in),"truncated index rows");
#endif
    }
    void find(const Case& c, Stats& st, std::vector<Word>& local) const {
        const Mask free{~c.used.lo,hi82^c.used.hi};
        uint32_t key=edge(free);
        const Word bad = (c.used.lo >> 14) | (Word{c.used.hi & 15} << 50);
        // Table-based 82 -> 60 projection, independent of hardware PEXT.
        std::array<std::array<Word,256>,11> project{};
        for (int i=0; i<60; ++i) project[c.point[i]/8][1u<<(c.point[i]%8)]=Word{1}<<i;
        for (auto& byte : project) for (unsigned v=1; v<256; ++v) {
            const unsigned single=v&(-v);
            byte[v]=byte[v^single] | byte[single];
        }
        for (uint32_t sub=key;; sub=(sub-1)&key) {
            const auto it=bins.find(sub);
            if (it!=bins.end()) {
                const Span s=it->second;
                st.index_tests += s.length;
                for (size_t i=s.offset, end=i+s.length; i<end; ++i) {
                    const Word mid=row_at(i);
                    if (mid & bad) continue;
                    Word lo=(mid<<14)|(sub&16383u);
                    const uint32_t hi=uint32_t(mid>>50)|((sub>>14)<<4);
                    Word row=0;
                    for (int b=0; b<8; ++b) {row |= project[b][lo&255]; lo >>= 8;}
                    row |= project[8][hi&255] | project[9][(hi>>8)&255] | project[10][hi>>16];
                    local.push_back(row);
                }
            }
            if (!sub) break;
        }
    }
};

class Search {
    const Clock::time_point deadline;
    const Word limit;
    const std::vector<int>& coordinates;
    const int width;
    // Negative residuals are exact and case-local. A direct-mapped collision
    // only evicts a previous key. Remaining points determine all legal rows.
    std::vector<Word> dead;
    std::array<std::vector<Word>,7> levels;
    std::array<std::vector<Word>,2> dense_columns, dense_survivors;
    std::array<int,64> rank{};
    std::array<Word,6> picked{};
    std::vector<Word> incident;
    bool dynamic, small_bitmap;
    // A 30-point remainder needs three disjoint rows. Testing this
    // directly avoids constructing the 20-point candidates up to the point
    // where the last complement is forced.
    bool split_three(int depth,Word free,const Word* rows,size_t n,int pivot) {
        const Word bit=Word{1}<<pivot;
        for(size_t i=0;i<n;++i) {
            Word a=rows[i];
            if(!(a&bit))continue;
            const Word remain=free^a;
            const Word other_pivot=remain&(-remain);
            for(size_t j=0;j<n;++j) {
                Word b=rows[j];
                if(!(b&other_pivot)||(a&b))continue;
                ++stats.leaves;
                if(valid_remainder(remain^b)) {
                    picked[depth]=a;picked[depth+1]=b;picked[depth+2]=remain^b;return true;
                }
            }
        }
        return false;
    }
    bool valid_remainder(Word m) const {
        Word diffs=0, hi=0, rev=0, rev_hi=0;
        int previous=-1;
        while (m) {
            int x=coordinates[take(m)];
            if (previous<0) {previous=x; rev=1; continue;}
            const int d=x-previous;
            Word lo=d<64 ? rev<<d : 0;
            Word up=d<64 ? (rev_hi<<d)|(rev>>(64-d)) : rev<<(d-64);
            if ((lo&diffs)||(up&hi)) return false;
            diffs|=lo; hi|=up; rev=lo|1; rev_hi=up; previous=x;
        }
        return true;
    }
    void tick(int depth) {
        if (stats.nodes==limit || ((stats.nodes&511)==0 && Clock::now()>=deadline)) throw Stop{};
        ++stats.nodes;
        ++stats.levels[depth];
    }
    static size_t filter(const Word* rows, size_t n, Word selected, Word* out) {
        size_t at=0;
        // Branchless compacting filter. The temporary store fits in n slots.
        for (size_t i=0; i<n; ++i) {
            const Word row=rows[i];
            out[at]=row;
            at += (row&selected)==0;
        }
        return at;
    }
    bool split_last(Word remaining, const Word* rows, size_t n, int pivot, int depth) {
        for (size_t i=0; i<n; ++i) {
            Word row=rows[i];
            if (!(row&(Word{1}<<pivot))) continue;
            ++stats.leaves;
            const Word other=remaining^row;
            if (valid_remainder(other)) {picked[depth]=row; picked[depth+1]=other;return true;}
        }
        return false;
    }
    int pivot_for(Word free, const Word* rows, size_t n, bool fast=false) {
        Word support=0;
        for (size_t i=0; i<n; ++i) support |= rows[i];
        if (support!=free) return -1;
        int pivot=0;
        while (!(free&(Word{1}<<rank[pivot]))) ++pivot;
        if (fast) return rank[pivot];
        if (!dynamic || n<12) return rank[pivot];
        // Bit-sliced per-point counters. One integer operation updates as
        // many as 60 column counts in parallel. Keep the points with the
        // lexicographically minimum binary count, from MSB to LSB.
        std::array<Word,32> planes{};
        int max_plane=0;
        for(size_t i=0;i<n;++i) {
            Word carry=rows[i];
            int bit=0;
            do {
                Word next=planes[bit]&carry;
                planes[bit++]^=carry;
                carry=next;
            } while(carry);
            if(bit>max_plane)max_plane=bit;
        }
        for(int bit=max_plane-1;bit>=0;--bit) {
            Word lower=free&~planes[bit];
            if(lower)free=lower;
        }
        return low(free);
    }
    // Exact support checks before allocation/compaction: one row must cover
    // each surviving point. Test points at the 40-point parent in ascending
    // degree order. Small exact scans typically reject a child immediately.
    struct Lists {
        const Word* rows=nullptr;
        std::array<size_t,65> starts{};
        std::array<int,64> order{};
        size_t count=0;
        Lists(Word free,const Word* in,size_t n,std::vector<Word>& storage) {
            if (!n)return;
            for (size_t i=0;i<n;++i) {
                Word mask=in[i];
                while (mask) ++starts[take(mask)+1];
            }
            std::partial_sum(starts.begin(),starts.end(),starts.begin());
            storage.resize(starts.back());
            auto offsets=starts;
            for (size_t i=0;i<n;++i) {
                Word mask=in[i];
                while (mask) storage[offsets[take(mask)]++]=in[i];
            }
            rows=storage.data();
            while (free) order[count++]=take(free);
            std::sort(order.begin(),order.begin()+count,[&](int a,int b){return degree(a)<degree(b);});
        }
        size_t degree(int p) const {return starts[p+1]-starts[p];}
        bool supports(Word remain, Word chosen) const {
            Word unsupported=remain;
            for(size_t i=0;i<count && unsupported;++i) {
                const int p=order[i];
                if (!(unsupported&(Word{1}<<p))) continue;
                bool hit=false;
                for(size_t j=starts[p];j<starts[p+1];++j) if (!(rows[j]&chosen)) {
                    unsupported &= ~rows[j];
                    hit=true;
                    break;
                }
                if(!hit)return false;
            }
            return true;
        }
    };
    // For 40-point nodes, one to four words per column usually suffice.
    // Use fixed-size templates so tests of whether a point has surviving
    // support compile to a handful of branchless AND/OR instructions.
    template<size_t Words>
    bool small(int depth, Word free, const Word* rows, size_t n, int pivot) {
        std::array<std::array<Word,Words>,64> col{};
        for(size_t i=0;i<n;++i) {
            Word row=rows[i];
            while(row)col[take(row)][i/64]|=Word{1}<<(i%64);
        }
        // Use the root rare-point ranking for support checks. Exact MRV
        // already selected pivot, so re-sorting 40 points at each node
        // only changes how early we can detect a zero-support point.
        std::array<int,64> order{};
        size_t count=0;
        for(int p:rank)if(free&(Word{1}<<p))order[count++]=p;
        auto& next=levels[depth+1];
        next.resize(n);
        for(size_t w=0;w<Words;++w) for(Word branches=col[pivot][w];branches;) {
            const Word chosen=rows[64*w+take(branches)], rest=free^chosen;
            std::array<Word,Words> candidates{};
            for(Word bits=chosen;bits;) {
                const auto& banned=col[take(bits)];
                for(size_t j=0;j<Words;++j)candidates[j]|=banned[j];
            }
            for(auto& word:candidates)word=~word;
            if(n%64)candidates.back()&=(Word{1}<<(n%64))-1;
            bool ok=true;
            for(size_t i=0;i<count;++i) {
                const int p=order[i];
                if(!(rest&(Word{1}<<p)))continue;
                Word supported=0;
                for(size_t j=0;j<Words;++j)supported|=candidates[j]&col[p][j];
                if(!supported) {ok=false;break;}
            }
            if(!ok) {++stats.prezero;continue;}
            size_t left=0;
            for(size_t j=0;j<Words;++j)for(Word bits=candidates[j];bits;)next[left++]=rows[64*j+take(bits)];
            stats.dense+=Words;stats.bitmaps[depth]+=Words;
            if(sparse(depth+1,rest,next.data(),left)) {picked[depth]=chosen;return true;}
        }
        return false;
    }
    bool sparse(int depth, Word free, const Word* rows, size_t n) {
        tick(depth);
        const int needed=pop(free)/width;
        if (n<size_t(needed)) return false;
        const size_t hash=(free*0x9e3779b185ebca87ULL ^ (free>>18)) & (dead.size()-1);
        if (dead[hash]==free) return false;
        const int pivot=pivot_for(free,rows,n,needed==2);
        if (pivot<0) {++stats.zero;dead[hash]=free;return false;}
        if (needed==2) {
            if (split_last(free,rows,n,pivot,depth)) return true;
        } else if (small_bitmap && needed==3) {
            if (split_three(depth,free,rows,n,pivot))return true;
        } else if (depth==1 && n>=512) {
            if (bitmap(depth,free,rows,n,pivot))return true;
        } else if (small_bitmap && needed==4 && n>=24 && n<=512) {
            switch ((n+63)/64) {
            case 1: if(small<1>(depth,free,rows,n,pivot))return true;break;
            case 2: if(small<2>(depth,free,rows,n,pivot))return true;break;
            case 3: if(small<3>(depth,free,rows,n,pivot))return true;break;
            case 4: if(small<4>(depth,free,rows,n,pivot))return true;break;
            case 5: if(small<5>(depth,free,rows,n,pivot))return true;break;
            case 6: if(small<6>(depth,free,rows,n,pivot))return true;break;
            case 7: if(small<7>(depth,free,rows,n,pivot))return true;break;
            case 8: if(small<8>(depth,free,rows,n,pivot))return true;break;
            }
        } else {
            // When four classes remain, almost all row choices leave a point
            // with no supporting row. Reuse per-point lists before filtering.
            auto& next=levels[depth+1];
            next.resize(n);
            const Word bit=Word{1}<<pivot;
            const bool use_lists=needed==4 && n>=24;
            const Lists lists(use_lists?free:0,rows,use_lists?n:0,incident);
            for (size_t i=0; i<n; ++i) {
                const Word chosen=rows[i];
                if (!(chosen&bit)) continue;
                if (use_lists && !lists.supports(free^chosen,chosen)) {++stats.prezero;continue;}
                stats.compares+=n; stats.comparisons[depth]+=n;
                const size_t left=filter(rows,n,chosen,next.data());
                if (sparse(depth+1,free^chosen,next.data(),left)) {picked[depth]=chosen;return true;}
            }
        }
        dead[hash]=free;
        return false;
    }
    // Compact point incidence for the root and 50-point nodes. Each
    // selected row bans the union of its ten point columns.
    bool bitmap(int depth,Word free,const Word* rows,size_t n,int pivot) {
        const size_t words=(n+63)/64;
        auto& col=dense_columns[depth];
        auto& survivors=dense_survivors[depth];
        col.assign(64*words,0);
        survivors.resize(words);
        const Word last=n%64 ? (Word{1}<<(n%64))-1 : ~Word{0};
        for (size_t i=0; i<n; ++i) {
            Word mask=rows[i];
            while (mask) col[take(mask)*words+i/64] |= Word{1}<<(i%64);
        }
        auto& next=levels[depth+1];
        next.resize(n);
        const Word* pcol=col.data()+pivot*words;
        for (size_t w=0; w<words; ++w) {
            Word branches=pcol[w];
            while (branches) {
                const Word chosen=rows[64*w+take(branches)];
                std::array<const Word*,64> banned{};
                Word bits=chosen;
                int k=0;
                while (bits) banned[k++]=col.data()+take(bits)*words;
                if(k==10) {
                    // Fixed column count and separate packing loop let GCC and
                    // clang vectorize the bitmap reduction on AVX2/AVX-512.
                    for(size_t b=0;b<words;++b) {
                        survivors[b]=~(banned[0][b]|banned[1][b]|banned[2][b]|banned[3][b]|banned[4][b]|
                                       banned[5][b]|banned[6][b]|banned[7][b]|banned[8][b]|banned[9][b]);
                    }
                } else {
                    for(size_t b=0;b<words;++b) {
                        Word mask=0;
                        for(int i=0;i<k;++i)mask|=banned[i][b];
                        survivors[b]=~mask;
                    }
                }
                survivors.back()&=last;
                size_t left=0;
                for(size_t b=0;b<words;++b)for(Word candidates=survivors[b];candidates;)next[left++]=rows[64*b+take(candidates)];
                stats.dense+=words; stats.bitmaps[depth]+=words;
                if (sparse(depth+1,free^chosen,next.data(),left)) {picked[depth]=chosen;return true;}
            }
        }
        return false;
    }
public:
    Stats stats;
    Search(Clock::time_point end, Word limit, const std::vector<int>& coordinates, int width,
           bool dynamic=true,bool small_bitmap=true)
        : deadline(end),limit(limit),coordinates(coordinates),width(width),dead(1u<<18),
          dynamic(dynamic),small_bitmap(small_bitmap) {}
    bool solve(Word mask, const std::vector<Word>& rows) {
        std::iota(rank.begin(),rank.end(),0);
        std::array<unsigned,64> freq{};
        for (Word row : rows) while (row) ++freq[take(row)];
        std::stable_sort(rank.begin(),rank.end(),[&](int a,int b){return freq[a]<freq[b];});
        const int capacity=pop(mask)/width;
        require(capacity>=2 && capacity<=6 && pop(mask)==capacity*width,"unsupported cover size");
        tick(0);
        const int pivot=pivot_for(mask,rows.data(),rows.size());
        if (pivot<0) {++stats.zero;return false;}
        if (capacity==2) return split_last(mask,rows.data(),rows.size(),pivot,0);
        return bitmap(0,mask,rows.data(),rows.size(),pivot);
    }
    const std::array<Word,6>& solution() const {return picked;}
};

void write_witness(const std::string& path, const Case& c, const std::array<Word,6>& solution) {
    std::vector<std::vector<int>> groups(c.fixed.begin(),c.fixed.end());
    Word covered=0;
    for (Word row : solution) {
        require(pop(row)==10 && !(covered&row),"invalid witness row sizes or overlap");
        covered |= row;
        std::vector<int> g;
        while (row) g.push_back(c.point[take(row)]);
        require(sidon_sums(g),"invalid witness equal sum");
        groups.push_back(g);
    }
    require(covered==all60,"invalid witness coverage");
    std::ofstream out(path+".tmp");
    require(bool(out),"could not create witness");
    out << "[\n";
    for (size_t j=0;j<groups.size();++j) {
        out << "  [";
        for (size_t i=0;i<groups[j].size();++i) out << (i ? "," : "") << groups[j][i]+1;
        out << (j+1==groups.size() ? "]\n" : "],\n");
    }
    out << "]\n";
    out.close();
    require(bool(out),"could not persist witness");
    std::filesystem::rename(path+".tmp",path);
}
int run(const std::string& index_name, const std::string& cases, const std::string& log,
        const std::string& witness, Word max_seconds, Word node_limit, bool dynamic, bool small_bitmap) {
    require(max_seconds && max_seconds<=1750 && node_limit,"invalid time/node budget");
    require(!std::filesystem::exists(log) && !std::filesystem::exists(witness) &&
            !std::filesystem::exists(witness+".tmp"),"use fresh log and witness paths");
    const auto started=Clock::now();
    const auto deadline=started+std::chrono::seconds(max_seconds);
    const Index index(index_name);
    const double index_s=seconds(started);
    std::ifstream in(cases);
    std::ofstream out(log);
    require(bool(in) && bool(out),"cannot open cases/log");
    out << "id\tstatus\troot_tens\tnodes\tcompares\tindex_tests\twall_s\ttail_checks\tzero_support\tdense_words\tnodes_by_depth\tprezero\tcompares_by_depth\tbitmap_words_by_depth\n" << std::flush;
    std::string line;
    unsigned finished=0,capped=0,found=0;
    std::unordered_set<std::string> ids;
    while (Clock::now()<deadline && std::getline(in,line)) {
        if (!line.empty() && line.back()=='\r') line.pop_back();
        if (line.empty() || line[0]=='#') continue;
        const Case c(line);
        require(ids.insert(c.id).second,"duplicate case ID");
        const auto begin=Clock::now();
        std::vector<int> coordinates(c.point.begin(),c.point.end());
        Search solver(deadline,node_limit,coordinates,10,dynamic,small_bitmap);
        std::vector<Word> rows;
        index.find(c,solver.stats,rows);
        std::string status="exhausted";
        try {
            if (solver.solve(all60,rows)) {
                write_witness(witness,c,solver.solution());
                status="witness"; ++found;
            } else ++finished;
        } catch (const Stop&) {status="budget"; ++capped;}
        const auto& s=solver.stats;
        out << c.id << '\t' << status << '\t' << rows.size() << '\t' << s.nodes << '\t'
            << s.compares << '\t' << s.index_tests << '\t' << std::fixed << std::setprecision(6) << seconds(begin)
            << '\t' << s.leaves << '\t' << s.zero << '\t' << s.dense << '\t';
        for (size_t i=0;i<6;++i) out << (i?",":"") << s.levels[i];
        out << '\t' << s.prezero << '\t';
        for (size_t i=0;i<6;++i) out << (i?",":"") << s.comparisons[i];
        out << '\t';
        for (size_t i=0;i<6;++i) out << (i?",":"") << s.bitmaps[i];
        out << '\n' << std::flush;
        require(bool(out),"log write failed");
        if (found) break;
    }
    require(!in.bad(),"read failed");
    std::cout << "finished=" << finished << " capped=" << capped << " witness=" << found
              << " index_s=" << index_s << " total_wall_s=" << seconds(started) << '\n';
    return 0;
}

bool reference(Word free, const std::vector<Word>& rows) {
    if (!free) return true;
    const Word pivot=free&(-free);
    for (Word row:rows) if ((row&pivot) && (row&free)==row && reference(free^row,rows)) return true;
    return false;
}
void selftest() {
    const auto deadline=Clock::now()+std::chrono::seconds(20);
    int checked=0,possible=0;
    // Small complete catalogs constructed independently by literal pair sums.
    // Contiguous coordinates add hard negative controls; shifted coordinates
    // test both sides of the 64-bit boundary in the difference mask.
    for (int gap : {0,65}) for (int span=8;span<=14;++span) for (int width=2;width<=5;++width) {
        std::vector<int> p(span);
        for (int a=0;a<span;++a) p[a]=a+(a>=span/2 ? gap : 0);
        std::vector<Word> all;
        for (Word row=1;row<(Word{1}<<span);++row) if (pop(row)==width) {
            std::vector<int> v;
            Word bits=row;
            while (bits) v.push_back(p[take(bits)]);
            if (sidon_sums(v)) all.push_back(row);
        }
        for (Word mask=1;mask<(Word{1}<<span);mask+=31) {
            if (pop(mask)<2*width || pop(mask)>6*width || pop(mask)%width) continue;
            std::vector<Word> rows;
            for (Word r:all) if ((r&mask)==r) rows.push_back(r);
            const bool want=reference(mask,rows);
            for (int mode=0;mode<3;++mode) {
                Search s(deadline,1000000,p,width,mode!=0,mode!=2);
                const bool result=s.solve(mask,rows);
                require(result==want,"differential exact cover failed");
            }
            ++checked;possible+=want;
        }
    }
    const std::vector<int> p={0,1,2,3,4,5,6,7};
    Search stopped(deadline,1,p,2);
    try {
        (void)stopped.solve(255,{3,12,48,192});
        throw std::runtime_error("node budget test failed");
    } catch (const Stop&) {}
    std::cout << "selftest=PASS instances=" << checked << " feasible=" << possible << '\n';
}
} // namespace

int main(int argc, char** argv) {
    try {
        if (argc==2 && std::string(argv[1])=="--selftest") {selftest(); return 0;}
        if (argc==4 && std::string(argv[1])=="build") {build(argv[2],argv[3]);return 0;}
        if ((argc==8 || argc==9) && std::string(argv[1])=="run") {
            const std::string mode=argc==8 ? "adaptive" : argv[8];
            require(mode=="adaptive" || mode=="static" || mode=="lists","unknown search policy");
            return run(argv[2],argv[3],argv[4],argv[5],integer(argv[6]),integer(argv[7]),
                       mode!="static",mode!="lists");
        }
        std::cerr << "two --selftest\ntwo build ten82.bin index.bin\n"
                  << "two run index.bin cases.tsv results.tsv witness.json seconds nodes [static]\n";
        return 2;
    } catch (const std::exception& e) {std::cerr << "error: " << e.what() << '\n';return 2;}
}
