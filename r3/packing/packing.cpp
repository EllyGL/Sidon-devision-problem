// Order-Statistic Budgeted Packing Solver for [82] 11^2 10^6 (Portable C++17, single thread).
//
// Completeness theorem (zero false negatives):
//   Let U subset [82] be the 60-point remainder of two disjoint 11-element Sidon classes,
//   and let S_10(U) be the complete catalog of 10-element Sidon subsets of U.
//   For ANY integer point weights q: U -> Z_{>=0}, let M = sum_{p in U} q(p) and W(R) = sum_{p in R} q(p).
//   Every partition of U into 6 disjoint sets {R_0,...,R_5} subset S_10(U) satisfies sum_{i=0}^5 W(R_i) = M.
//   Sorting the 6 sets by (W(R), catalog_index) uniquely orders R_(0) < R_(1) < R_(2) < R_(3) < R_(4) < R_(5):
//     1) Prefix lower bound at remaining count k with remaining weight budget remM (and candidates sorted by W):
//        Choosing cand[i] requires k-1 subsequent sets from indices >= i+1, each of weight >= candW[i+1], so
//            candW[i] + (k - 1) * candW[i + 1] <= remM.
//     2) Lookahead upper cutoff on ALL remaining candidates:
//        Because the remaining k-1 sets all have weight >= minNextW and sum to remNext = remM - candW[i],
//        NO single remaining set can have weight exceeding
//            maxFutureW = remNext - (k - 2) * minNextW.
//        Since cand is sorted by W ascending, compatibility filtering stops immediately once candW[j] > maxFutureW!
//     3) Union-cover fail-fast: at every step, (bitwise_OR(next_cand) & freeNext) == freeNext is required.
//
// Build (Linux x86-64):
//   g++ -O3 -march=native -DNDEBUG -std=c++17 r3/packing/packing.cpp -o r3/packing/packing
// Usage:
//   r3/packing/packing --selftest
//   r3/packing/packing r2/four/ten82.bin manifest.tsv seconds_budget node_limit_per_case results.tsv witness.json
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>

namespace {
using Word = uint64_t;
using Clock = std::chrono::steady_clock;

constexpr size_t CATALOG_TEN82 = 17249580;
constexpr Word ALL60 = (Word{1} << 60) - 1;
constexpr uint32_t HI82_MASK = (1u << 18) - 1u;

inline int pop64(Word x) {
#if defined(__GNUC__) || defined(__clang__)
    return __builtin_popcountll(x);
#else
    x -= (x >> 1) & 0x5555555555555555ULL;
    x = (x & 0x3333333333333333ULL) + ((x >> 2) & 0x3333333333333333ULL);
    return static_cast<int>((((x + (x >> 4)) & 0x0f0f0f0f0f0f0f0fULL) * 0x0101010101010101ULL) >> 56);
#endif
}

inline int ctz64(Word x) {
#if defined(__GNUC__) || defined(__clang__)
    return __builtin_ctzll(x);
#else
    static const int db[64] = {
        0,1,48,2,57,49,28,3,61,58,50,42,38,29,17,4,62,55,59,36,53,51,43,22,45,39,33,30,24,18,12,5,
        63,47,56,27,60,41,37,16,54,35,52,21,44,32,23,11,46,26,40,15,34,20,31,10,25,14,19,9,13,8,7,6
    };
    return db[((x & (0ULL - x)) * 0x03f79d71b4cb0a89ULL) >> 58];
#endif
}

inline int take64(Word& x) {
    int p = ctz64(x);
    x &= x - 1;
    return p;
}

void require(bool cond, const char* msg) {
    if (!cond) throw std::runtime_error(msg);
}

std::vector<std::string> split_str(const std::string& s, char sep) {
    std::vector<std::string> out;
    std::istringstream iss(s);
    std::string item;
    while (std::getline(iss, item, sep)) out.push_back(item);
    return out;
}

bool is_sidon_pts(const int* pts, int len) {
    bool seen[256] = {};
    for (int i = 0; i < len; ++i) {
        for (int j = 0; j <= i; ++j) {
            int s = pts[i] + pts[j];
            if (seen[s]) return false;
            seen[s] = true;
        }
    }
    return true;
}

bool is_sidon_local(Word mask, const int* u_pts, int r_size) {
    int pts[16];
    int k = 0;
    Word t = mask;
    while (t) {
        if (k == r_size) return false;
        pts[k++] = u_pts[take64(t)];
    }
    return k == r_size && is_sidon_pts(pts, r_size);
}

Word read_le64(const unsigned char* p) {
    Word v = 0;
    for (int i = 0; i < 8; ++i) v |= Word{p[i]} << (8 * i);
    return v;
}

uint32_t read_le32(const unsigned char* p) {
    uint32_t v = 0;
    for (int i = 0; i < 4; ++i) v |= uint32_t{p[i]} << (8 * i);
    return v;
}

// Direct-mapped 24-bit edge bucket index (low 12 bits 0..11 + high 12 bits 70..81; 58 middle bits fit in uint64_t).
struct TenIndex {
    std::vector<uint32_t> offsets;
    std::vector<Word> mids;

    static inline uint32_t edge24(Word lo, uint32_t hi) {
        return static_cast<uint32_t>(lo & 0xFFFULL) | (((hi >> 6) & 0xFFFU) << 12);
    }
    static inline Word mid58(Word lo, uint32_t hi) {
        return (lo >> 12) | (Word{hi & 0x3FU} << 52);
    }

    void load(const std::string& path) {
        std::ifstream f(path, std::ios::binary | std::ios::ate);
        require(bool(f), "cannot open ten82.bin");
        auto fsz = f.tellg();
        require(fsz == static_cast<std::streamoff>(CATALOG_TEN82 * 12), "unexpected ten82.bin size");
        f.seekg(0);

        std::vector<unsigned char> raw(CATALOG_TEN82 * 12);
        f.read(reinterpret_cast<char*>(raw.data()), static_cast<std::streamsize>(raw.size()));
        require(bool(f), "failed reading ten82.bin");

        offsets.assign((1u << 24) + 1u, 0u);
        for (size_t i = 0; i < CATALOG_TEN82; ++i) {
            const unsigned char* p = &raw[12 * i];
            Word lo = read_le64(p);
            uint32_t hi = read_le32(p + 8);
            require((hi & ~HI82_MASK) == 0 && pop64(lo) + pop64(hi) == 10, "invalid 10-mark entry in catalog");
            offsets[edge24(lo, hi) + 1]++;
        }
        for (size_t i = 1; i <= (1u << 24); ++i) offsets[i] += offsets[i - 1];
        require(offsets[1u << 24] == CATALOG_TEN82, "index offset total mismatch");

        mids.resize(CATALOG_TEN82);
        std::vector<uint32_t> cur = offsets;
        for (size_t i = 0; i < CATALOG_TEN82; ++i) {
            const unsigned char* p = &raw[12 * i];
            Word lo = read_le64(p);
            uint32_t hi = read_le32(p + 8);
            uint32_t e = edge24(lo, hi);
            mids[cur[e]++] = mid58(lo, hi);
        }
    }

    std::vector<Word> extract60(Word used_lo, uint32_t used_hi, std::array<int, 60>& u_pts) const {
        Word free_lo = ~used_lo;
        uint32_t free_hi = (~used_hi) & HI82_MASK;
        std::array<int, 60> coord{};
        int q = 0;
        for (int p = 0; p < 82; ++p) {
            bool ok = (p < 64) ? (((free_lo >> p) & 1ULL) != 0) : (((free_hi >> (p - 64)) & 1U) != 0);
            if (ok) {
                require(q < 60, "more than 60 free points");
                coord[q] = p;
                u_pts[q] = p + 1;
                ++q;
            }
        }
        require(q == 60, "fewer than 60 free points");

        std::array<std::array<Word, 256>, 11> lut{};
        for (int i = 0; i < 60; ++i) lut[coord[i] >> 3][1u << (coord[i] & 7)] = Word{1} << i;
        for (auto& blk : lut) {
            for (int m = 1; m < 256; ++m) blk[m] = blk[m & -m] | blk[m & (m - 1)];
        }

        uint32_t free_edge = edge24(free_lo, free_hi);
        Word used_mid = mid58(used_lo, used_hi);
        std::vector<Word> res;
        res.reserve(160000);

        for (uint32_t sub = free_edge;; sub = (sub - 1u) & free_edge) {
            uint32_t st = offsets[sub], en = offsets[sub + 1];
            Word e_lo = Word{sub & 0xFFFU};
            uint32_t e_hi_top = ((sub >> 12) & 0xFFFU) << 6;
            for (uint32_t idx = st; idx < en; ++idx) {
                Word mid = mids[idx];
                if (mid & used_mid) continue;
                Word lo = e_lo | (mid << 12);
                uint32_t hi = e_hi_top | static_cast<uint32_t>(mid >> 52);
                Word packed =
                    lut[0][lo & 0xFF] |
                    lut[1][(lo >> 8) & 0xFF] |
                    lut[2][(lo >> 16) & 0xFF] |
                    lut[3][(lo >> 24) & 0xFF] |
                    lut[4][(lo >> 32) & 0xFF] |
                    lut[5][(lo >> 40) & 0xFF] |
                    lut[6][(lo >> 48) & 0xFF] |
                    lut[7][(lo >> 56) & 0xFF] |
                    lut[8][hi & 0xFF] |
                    lut[9][(hi >> 8) & 0xFF] |
                    lut[10][(hi >> 16) & 0xFF];
                res.push_back(packed);
            }
            if (sub == 0) break;
        }
        return res;
    }
};

struct BudgetStop {};

struct SolveStats {
    std::string status;
    size_t root_rows = 0;
    int best_M = 0;
    uint64_t d0 = 0, d1_pairs = 0, d2 = 0, d3_plus = 0, leaves = 0, scans = 0;
    std::vector<Word> witness;
    uint64_t total_nodes() const { return d0 + d1_pairs + d2 + d3_plus; }
};

class OrderSolver {
    const int* u_pts_;
    int n_u_, k_goal_, r_size_;
    uint64_t node_limit_;
    bool has_deadline_;
    Clock::time_point deadline_;
    std::vector<std::vector<Word>> buf_;
    std::vector<std::vector<int>> bufw_;
    std::vector<Word> chosen_;

public:
    SolveStats stats;

    OrderSolver(const int* u_pts, int n_u, int k_goal, int r_size, uint64_t node_limit, bool has_deadline, Clock::time_point deadline)
        : u_pts_(u_pts), n_u_(n_u), k_goal_(k_goal), r_size_(r_size),
          node_limit_(node_limit), has_deadline_(has_deadline), deadline_(deadline),
          buf_(k_goal + 1), bufw_(k_goal + 1), chosen_(k_goal, 0) {}

    bool dfs(Word free_mask, int k, int rem_h, int len, bool ordered) {
        if (len < k) return false;
        int depth = k_goal_ - k;
        const Word* cand = buf_[depth].data();
        const int* candw = bufw_[depth].data();

        if (k == 1) {
            ++stats.d3_plus;
            for (int i = 0; i < len; ++i) {
                if (cand[i] == free_mask) {
                    chosen_[depth] = free_mask;
                    return true;
                }
            }
            return false;
        }

        if (k == 2) {
            ++stats.d3_plus;
            if ((stats.total_nodes() & 255ULL) == 0) {
                if (stats.total_nodes() > node_limit_) throw BudgetStop();
                if (has_deadline_ && Clock::now() >= deadline_) throw BudgetStop();
            }
            Word u = 0;
            for (int i = 0; i < len; ++i) u |= cand[i];
            if ((u & free_mask) != free_mask) return false;
            if (ordered) {
                for (int i = 0; i < len; ++i) {
                    if (2 * candw[i] > rem_h) break;
                    Word r = cand[i];
                    Word tail = free_mask ^ r;
                    ++stats.leaves;
                    if (is_sidon_local(tail, u_pts_, r_size_)) {
                        chosen_[depth] = r;
                        chosen_[depth + 1] = tail;
                        return true;
                    }
                }
                return false;
            } else {
                Word pbit = free_mask & (0ULL - free_mask);
                for (int i = 0; i < len; ++i) {
                    Word r = cand[i];
                    if (r & pbit) {
                        Word tail = free_mask ^ r;
                        ++stats.leaves;
                        if (is_sidon_local(tail, u_pts_, r_size_)) {
                            chosen_[depth] = r;
                            chosen_[depth + 1] = tail;
                            return true;
                        }
                    }
                }
                return false;
            }
        }

        if (depth == 0) ++stats.d0;
        else if (depth == 1) ++stats.d1_pairs;
        else if (depth == 2) ++stats.d2;
        else ++stats.d3_plus;

        if ((stats.total_nodes() & 255ULL) == 0) {
            if (stats.total_nodes() > node_limit_) throw BudgetStop();
            if (has_deadline_ && Clock::now() >= deadline_) throw BudgetStop();
        }

        int pdeg[64] = {};
        Word cov = 0;
        for (int i = 0; i < len; ++i) {
            Word r = cand[i];
            cov |= r;
            Word t = r;
            while (t) pdeg[take64(t)]++;
        }
        if ((cov & free_mask) != free_mask) return false;

        int mrv_pt = -1, mrv_deg = std::numeric_limits<int>::max();
        Word tf = free_mask;
        while (tf) {
            int p = take64(tf);
            if (pdeg[p] < mrv_deg) {
                mrv_deg = pdeg[p];
                mrv_pt = p;
                if (mrv_deg <= 1) break;
            }
        }
        if (mrv_deg == 0) return false;

        int ord_count = std::numeric_limits<int>::max();
        if (ordered) {
            ord_count = 0;
            int max_start = len - (k - 1);
            while (ord_count < max_start && candw[ord_count] + (k - 1) * candw[ord_count + 1] <= rem_h) {
                ++ord_count;
            }
            if (ord_count == 0) return false;
        }

        Word* nxt = buf_[depth + 1].data();
        int* nxtw = bufw_[depth + 1].data();
        bool use_order = ordered && ((depth <= 1 && k_goal_ >= 5) || ord_count <= mrv_deg);

        if (use_order) {
            for (int i = 0; i < ord_count; ++i) {
                if (i + 1 >= len) break;
                if ((i & 127) == 0 && has_deadline_ && Clock::now() >= deadline_) throw BudgetStop();
                Word r = cand[i];
                int w = candw[i];
                int rem_next = rem_h - w;
                int min_next_w = candw[i + 1];
                if ((k - 1) * min_next_w > rem_next) break;
                int max_future_w = rem_next - (k - 2) * min_next_w;

                int nlen = 0;
                Word cov_next = 0;
                int j = i + 1;
                for (; j < len; ++j) {
                    int wj = candw[j];
                    if (wj > max_future_w) break;
                    Word s = cand[j];
                    if ((r & s) == 0) {
                        nxt[nlen] = s;
                        nxtw[nlen] = wj;
                        ++nlen;
                        cov_next |= s;
                    }
                }
                stats.scans += static_cast<uint64_t>(j - (i + 1));
                Word free_next = free_mask ^ r;
                if (nlen >= k - 1 && (cov_next & free_next) == free_next) {
                    chosen_[depth] = r;
                    if (dfs(free_next, k - 1, rem_next, nlen, true)) return true;
                }
            }
            return false;
        } else {
            Word pbit = Word{1} << mrv_pt;
            int min_cand_w = candw[0];
            for (int i = 0; i < len; ++i) {
                Word r = cand[i];
                if ((r & pbit) == 0) continue;
                int w = candw[i];
                int rem_next = rem_h - w;
                if ((k - 1) * min_cand_w > rem_next) continue;
                int max_future_w = rem_next - (k - 2) * min_cand_w;

                int nlen = 0;
                Word cov_next = 0;
                int j = 0;
                for (; j < len; ++j) {
                    int wj = candw[j];
                    if (wj > max_future_w) break;
                    Word s = cand[j];
                    if ((r & s) == 0) {
                        nxt[nlen] = s;
                        nxtw[nlen] = wj;
                        ++nlen;
                        cov_next |= s;
                    }
                }
                stats.scans += static_cast<uint64_t>(j);
                Word free_next = free_mask ^ r;
                if (nlen >= k - 1 && (cov_next & free_next) == free_next) {
                    chosen_[depth] = r;
                    if (dfs(free_next, k - 1, rem_next, nlen, false)) return true;
                }
            }
            return false;
        }
    }

    SolveStats run(const std::vector<Word>& raw_rows) {
        require(n_u_ == k_goal_ * r_size_ && n_u_ <= 60, "invalid n_u / k_goal / r_size");
        Word all_mask = (Word{1} << n_u_) - 1;
        stats.root_rows = raw_rows.size();
        if (static_cast<int>(raw_rows.size()) < k_goal_) {
            stats.status = "exhausted";
            return stats;
        }

        Word union_all = 0;
        std::vector<int> deg(n_u_, 0);
        for (Word r : raw_rows) {
            union_all |= r;
            Word t = r;
            while (t) deg[take64(t)]++;
        }
        if ((union_all & all_mask) != all_mask) {
            stats.status = "exhausted";
            return stats;
        }

        std::vector<int> best_q(n_u_, 0);
        int best_m = 0;
        uint64_t best_est = std::numeric_limits<uint64_t>::max();

        auto try_price = [&](const std::vector<int>& q) {
            int M = 0, max_q = 0;
            for (int p = 0; p < n_u_; ++p) {
                M += q[p];
                if (q[p] > max_q) max_q = q[p];
            }
            int max_row_w = r_size_ * max_q;
            std::vector<uint64_t> cnt(max_row_w + 1, 0);
            for (Word r : raw_rows) {
                Word t = r;
                int w = 0;
                while (t) w += q[take64(t)];
                cnt[w]++;
            }
            std::vector<uint64_t> pref(max_row_w + 1, 0);
            uint64_t acc = 0;
            for (int w = 0; w <= max_row_w; ++w) {
                acc += cnt[w];
                pref[w] = acc;
            }
            uint64_t est = 0;
            if (k_goal_ >= 2) {
                for (int w0 = 0; k_goal_ * w0 <= M && w0 <= max_row_w; ++w0) {
                    if (!cnt[w0]) continue;
                    for (int w1 = w0; w0 + (k_goal_ - 1) * w1 <= M && w1 <= max_row_w; ++w1) {
                        if (!cnt[w1]) continue;
                        uint64_t pairs = (w1 == w0) ? (cnt[w0] * (cnt[w0] - 1) / 2) : (cnt[w0] * cnt[w1]);
                        int max_fut = std::min(max_row_w, M - w0 - std::max(0, k_goal_ - 2) * w1);
                        uint64_t scan_len = (max_fut >= 0 && pref[max_fut] > 0) ? pref[max_fut] : 1ULL;
                        if (pairs > 0 && pairs > best_est / scan_len) return;
                        est += pairs * scan_len;
                        if (est >= best_est) return;
                    }
                }
            }
            if (est < best_est) {
                best_est = est;
                best_m = M;
                best_q = q;
            }
        };

        try_price(std::vector<int>(n_u_, 0));
        auto mm = std::minmax_element(deg.begin(), deg.end());
        int min_d = *mm.first, max_d = *mm.second;
        if (max_d > min_d) {
            for (double gamma : {0.8, 1.2, 1.6, 2.2, 3.0, 4.0}) {
                std::vector<int> q(n_u_, 0);
                for (int p = 0; p < n_u_; ++p) {
                    double norm = static_cast<double>(deg[p] - min_d) / static_cast<double>(max_d - min_d);
                    q[p] = static_cast<int>(std::lround(64.0 * std::pow(norm, gamma)));
                }
                try_price(q);
            }
        }
        std::vector<int> heavy(n_u_);
        std::iota(heavy.begin(), heavy.end(), 0);
        std::sort(heavy.begin(), heavy.end(), [&](int a, int b) { return deg[a] > deg[b]; });
        int step = std::max(1, n_u_ / 15);
        for (int m = std::max(1, n_u_ / 4); m <= (3 * n_u_) / 5; m += step) {
            std::vector<int> q(n_u_, 0);
            for (int k = 0; k < m; ++k) q[heavy[k]] = 1;
            try_price(q);
        }
        stats.best_M = best_m;

        int max_q_val = *std::max_element(best_q.begin(), best_q.end());
        int max_possible_w = r_size_ * max_q_val;
        std::vector<std::vector<Word>> by_w(max_possible_w + 1);
        for (Word r : raw_rows) {
            Word t = r;
            int w = 0;
            while (t) w += best_q[take64(t)];
            by_w[w].push_back(r);
        }

        size_t n_rows = raw_rows.size();
        for (int d = 0; d <= k_goal_; ++d) {
            buf_[d].resize(n_rows);
            bufw_[d].resize(n_rows);
        }
        size_t pos = 0;
        for (int w = 0; w <= max_possible_w; ++w) {
            for (Word r : by_w[w]) {
                buf_[0][pos] = r;
                bufw_[0][pos] = w;
                ++pos;
            }
        }

        try {
            bool ok = dfs(all_mask, k_goal_, best_m, static_cast<int>(n_rows), true);
            stats.status = ok ? "witness" : "exhausted";
            if (ok) stats.witness = chosen_;
        } catch (const BudgetStop&) {
            stats.status = "budget";
        }
        return stats;
    }
};

bool brute_partition(Word rem, int k, const std::vector<Word>& rows) {
    if (k == 0) return rem == 0;
    Word low_bit = rem & (0ULL - rem);
    for (Word r : rows) {
        if ((r & low_bit) && (r & rem) == r) {
            if (brute_partition(rem ^ r, k - 1, rows)) return true;
        }
    }
    return false;
}

void run_selftest() {
    struct SmallCase { std::vector<int> u; int k; int r; };
    std::vector<SmallCase> cases = {
        {{1,2,3,4,5,6}, 2, 3},
        {{1,2,3,4,5,6,7,8}, 2, 4},
        {{1,2,4,5,8,10}, 3, 2},
        {{1,2,3,4,5,6,7,8,9,10,11,12}, 3, 4},
        {{1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}, 3, 5},
        {{1,2,3,4,5,6,7,8,9,10,11,12}, 6, 2},
        {{1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18}, 6, 3},
    };
    int sat_count = 0;
    for (const auto& tc : cases) {
        int n = static_cast<int>(tc.u.size());
        std::vector<Word> rows;
        for (Word m = 1; m < (Word{1} << n); ++m) {
            if (pop64(m) == tc.r && is_sidon_local(m, tc.u.data(), tc.r)) rows.push_back(m);
        }
        bool expect = brute_partition((Word{1} << n) - 1, tc.k, rows);
        OrderSolver solver(tc.u.data(), n, tc.k, tc.r, std::numeric_limits<uint64_t>::max(), false, Clock::now());
        auto st = solver.run(rows);
        require((st.status == "witness") == expect, "selftest mismatch against brute force");
        if (expect) {
            ++sat_count;
            Word cov = 0;
            for (Word rm : st.witness) {
                require((cov & rm) == 0 && is_sidon_local(rm, tc.u.data(), tc.r), "invalid small witness");
                cov |= rm;
            }
            require(cov == (Word{1} << n) - 1, "incomplete small witness cover");
        }
    }

    // 60-point 6x10 positive control from xiu80 first 6 classes + random Sidon distractors
    const int xiu6[6][10] = {
        {18,20,32,39,47,50,63,67,72,73},
        {11,12,17,21,34,37,45,52,64,66},
        {8,10,19,25,26,46,49,54,68,80},
        {6,9,16,27,35,40,60,62,76,77},
        {5,7,15,22,28,31,56,70,74,75},
        {4,13,36,38,42,43,55,58,69,79}
    };
    std::vector<int> u60;
    for (int i = 0; i < 6; ++i) for (int j = 0; j < 10; ++j) u60.push_back(xiu6[i][j]);
    std::sort(u60.begin(), u60.end());
    require(u60.size() == 60, "bad u60 size");
    int pos_map[83];
    std::fill(std::begin(pos_map), std::end(pos_map), -1);
    for (int i = 0; i < 60; ++i) pos_map[u60[i]] = i;

    std::unordered_set<Word> syn_set;
    for (int i = 0; i < 6; ++i) {
        require(is_sidon_pts(xiu6[i], 10), "xiu6 row not Sidon");
        Word m = 0;
        for (int j = 0; j < 10; ++j) m |= Word{1} << pos_map[xiu6[i][j]];
        syn_set.insert(m);
    }
    std::mt19937 rng(12345);
    std::vector<int> perm = u60;
    for (int trial = 0; trial < 8000 && syn_set.size() < 2500; ++trial) {
        std::shuffle(perm.begin(), perm.end(), rng);
        int picked[10];
        int cnt = 0;
        bool sums[200] = {};
        for (int x : perm) {
            bool ok = !sums[2 * x];
            for (int i = 0; i < cnt && ok; ++i) if (sums[picked[i] + x]) ok = false;
            if (ok) {
                sums[2 * x] = true;
                for (int i = 0; i < cnt; ++i) sums[picked[i] + x] = true;
                picked[cnt++] = x;
                if (cnt == 10) break;
            }
        }
        if (cnt == 10) {
            Word m = 0;
            for (int i = 0; i < 10; ++i) m |= Word{1} << pos_map[picked[i]];
            syn_set.insert(m);
        }
    }
    std::vector<Word> syn_rows(syn_set.begin(), syn_set.end());
    OrderSolver solver60(u60.data(), 60, 6, 10, std::numeric_limits<uint64_t>::max(), false, Clock::now());
    auto st60 = solver60.run(syn_rows);
    require(st60.status == "witness", "failed 60-point 6x10 positive control");
    Word cov60 = 0;
    for (Word rm : st60.witness) {
        require((cov60 & rm) == 0 && is_sidon_local(rm, u60.data(), 10), "invalid 60-point witness");
        cov60 |= rm;
    }
    require(cov60 == ALL60, "incomplete 60-point cover");

    std::cout << "selftest=PASS small_cases=" << cases.size()
              << " sat=" << sat_count
              << " syn60_rows=" << syn_rows.size()
              << " syn60_status=" << st60.status << "\n";
}

void parse_fixed82(const std::string& spec, Word& lo, uint32_t& hi, std::array<std::array<int, 11>, 2>& groups) {
    lo = 0;
    hi = 0;
    auto parts = split_str(spec, '/');
    require(parts.size() == 2, "expected 2 fixed 11-classes");
    for (int g = 0; g < 2; ++g) {
        auto toks = split_str(parts[g], ',');
        require(toks.size() == 11, "fixed class must have 11 points");
        for (int i = 0; i < 11; ++i) groups[g][i] = std::stoi(toks[i]);
        std::sort(groups[g].begin(), groups[g].end());
        require(is_sidon_pts(groups[g].data(), 11), "fixed 11-class is not Sidon");
        for (int x : groups[g]) {
            require(x >= 1 && x <= 82, "fixed point out of [1..82]");
            int p = x - 1;
            if (p < 64) {
                require(((lo >> p) & 1ULL) == 0, "overlapping fixed 11-classes");
                lo |= Word{1} << p;
            } else {
                require(((hi >> (p - 64)) & 1U) == 0, "overlapping fixed 11-classes");
                hi |= 1U << (p - 64);
            }
        }
    }
}

std::string format_group_json(const int* pts, int len) {
    std::ostringstream oss;
    oss << "[";
    for (int i = 0; i < len; ++i) {
        if (i) oss << ",";
        oss << pts[i];
    }
    oss << "]";
    return oss.str();
}

} // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--selftest") {
            run_selftest();
            return 0;
        }
        if (argc != 7) {
            std::cerr << "usage: packing ten82.bin manifest.tsv seconds_budget node_limit_per_case results.tsv witness.json\n";
            return 2;
        }
        std::string ten_path = argv[1];
        std::string manifest_path = argv[2];
        double sec_budget = std::stod(argv[3]);
        uint64_t node_limit = std::stoull(argv[4]);
        std::string out_path = argv[5];
        std::string witness_path = argv[6];

        require(!std::ifstream(out_path).good() && !std::ifstream(witness_path).good(), "output or witness file already exists");

        auto t_start = Clock::now();
        auto deadline = t_start + std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double>(sec_budget));

        TenIndex ix;
        ix.load(ten_path);
        double idx_s = std::chrono::duration<double>(Clock::now() - t_start).count();
        std::cout << std::fixed << std::setprecision(3) << "index_loaded_s=" << idx_s << "\n";

        std::ifstream manifest(manifest_path);
        require(bool(manifest), "cannot open manifest");
        std::ofstream out(out_path);
        require(bool(out), "cannot open results.tsv");
        out << "case\tstatus\troot_tens\tbest_M\td0\td1_pairs\td2\td3_plus\ttotal_nodes\tleaves\tscans\textract_s\tsolve_s\twall_s\n";

        int tried = 0, exhausted = 0, budgeted = 0;
        std::string line;
        while (std::getline(manifest, line)) {
            if (!line.empty() && line.back() == '\r') line.pop_back();
            if (line.empty() || line[0] == '#') continue;
            if (Clock::now() >= deadline) break;

            auto cols = split_str(line, '\t');
            require(cols.size() == 5 && cols[1] == "82" && cols[2] == "11,11,10,10,10,10,10,10", "invalid manifest row");

            Word used_lo = 0;
            uint32_t used_hi = 0;
            std::array<std::array<int, 11>, 2> fixed_groups{};
            parse_fixed82(cols[3], used_lo, used_hi, fixed_groups);

            auto t_case = Clock::now();
            std::array<int, 60> u_pts{};
            auto rows = ix.extract60(used_lo, used_hi, u_pts);
            auto t_after_ext = Clock::now();

            OrderSolver solver(u_pts.data(), 60, 6, 10, node_limit, true, deadline);
            auto st = solver.run(rows);
            auto t_end = Clock::now();

            double ext_s = std::chrono::duration<double>(t_after_ext - t_case).count();
            double slv_s = std::chrono::duration<double>(t_end - t_after_ext).count();
            double wall_s = std::chrono::duration<double>(t_end - t_case).count();

            ++tried;
            if (st.status == "exhausted") ++exhausted;
            else if (st.status == "budget") ++budgeted;

            out << cols[0] << '\t' << st.status << '\t' << st.root_rows << '\t' << st.best_M << '\t'
                << st.d0 << '\t' << st.d1_pairs << '\t' << st.d2 << '\t' << st.d3_plus << '\t'
                << st.total_nodes() << '\t' << st.leaves << '\t' << st.scans << '\t'
                << std::fixed << std::setprecision(4) << ext_s << '\t' << slv_s << '\t' << wall_s << '\n' << std::flush;

            if (st.status == "witness") {
                std::vector<std::array<int, 10>> six_tens(6);
                bool seen82[83] = {};
                for (int g = 0; g < 2; ++g) {
                    require(is_sidon_pts(fixed_groups[g].data(), 11), "fixed witness check failed");
                    for (int x : fixed_groups[g]) {
                        require(!seen82[x], "duplicate point in witness");
                        seen82[x] = true;
                    }
                }
                for (int c = 0; c < 6; ++c) {
                    Word m = st.witness[c];
                    require(pop64(m) == 10, "witness row size != 10");
                    int k = 0;
                    while (m) six_tens[c][k++] = u_pts[take64(m)];
                    std::sort(six_tens[c].begin(), six_tens[c].end());
                    require(is_sidon_pts(six_tens[c].data(), 10), "witness 10-row not Sidon");
                    for (int x : six_tens[c]) {
                        require(!seen82[x], "duplicate point in witness 10-row");
                        seen82[x] = true;
                    }
                }
                for (int x = 1; x <= 82; ++x) require(seen82[x], "missing point in witness");

                std::ofstream wf(witness_path);
                require(bool(wf), "cannot write witness file");
                wf << "[\n  " << format_group_json(fixed_groups[0].data(), 11)
                   << ",\n  " << format_group_json(fixed_groups[1].data(), 11);
                for (int c = 0; c < 6; ++c) wf << ",\n  " << format_group_json(six_tens[c].data(), 10);
                wf << "\n]\n";
                wf.close();
                require(bool(wf), "witness flush failed");
                std::cout << "WITNESS_FOUND case=" << cols[0] << " path=" << witness_path << "\n";
                return 0;
            }
        }

        double total_s = std::chrono::duration<double>(Clock::now() - t_start).count();
        std::cout << "summary tried=" << tried << " exhausted=" << exhausted
                  << " budget=" << budgeted << " total_wall_s=" << std::fixed << std::setprecision(3) << total_s << "\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "error: " << e.what() << "\n";
        return 2;
    }
}
