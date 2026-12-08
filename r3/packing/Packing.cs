// Order-Statistic Budgeted Packing Solver for [82] 11^2 10^6 (C# 5 / Mono compatible, single thread).
//
// Algorithm (distinct from MRV exact cover in r3/two and wing/LP price branching in r3/twoedge):
//   1. Assign each of the 60 remainder points p in U an exact non-negative integer degree-tier weight
//      q(p) in [0..64] minimizing the exact analytical scan-work functional
//          Sum_{6*w0 <= M} Sum_{w0 + 5*w1 <= M} Pairs(w0, w1) * PrefixCount(M - w0 - 4*w1),
//      where M = Sum_{p in U} q(p) is the exact invariant weight sum of ANY 6-partition of U.
//   2. Sort all candidate 10-element Sidon sets R in S_10(U) by W(R) = Sum_{p in R} q(p) ascending.
//      In ANY valid 6-partition {R_(0) < R_(1) < R_(2) < R_(3) < R_(4) < R_(5)} ordered by (W(R), index):
//        - Remaining sum invariance: W_(d) + ... + W_(5) = remM.
//        - Lookahead lower bound: W_(d) + (k - 1) * W_min_next <= remM (where k = 6 - d).
//        - Lookahead upper cutoff: NO single future row can exceed maxFutureW = remM - W_(d) - (k - 2) * W_min_next!
//          Because candidates are sorted by W, inner compatibility filtering HALTS as soon as W(s) > maxFutureW!
//        - Hybrid min-branching at k <= 4: compares contiguous order-statistic prefix length vs MRV point degree,
//          while preserving upper-cutoff `maxFutureW` and union-cover fail-fast `(union & free) == free` in BOTH modes.
//
// Modes:
//   Packing.exe --selftest
//   Packing.exe ten82.bin manifest.tsv seconds_budget node_limit_per_case results.tsv witness.json
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;

static class Packing {
    const int CATALOG_TEN82 = 17249580;
    const ulong ALL60 = (1UL << 60) - 1;

    static int Pop(ulong x) {
        unchecked {
            x -= (x >> 1) & 0x5555555555555555UL;
            x = (x & 0x3333333333333333UL) + ((x >> 2) & 0x3333333333333333UL);
            return (int)((((x + (x >> 4)) & 0x0f0f0f0f0f0f0f0fUL) * 0x0101010101010101UL) >> 56);
        }
    }
    static readonly int[] DB = {0,1,48,2,57,49,28,3,61,58,50,42,38,29,17,4,62,55,59,36,53,51,43,22,45,39,33,30,24,18,12,5,63,47,56,27,60,41,37,16,54,35,52,21,44,32,23,11,46,26,40,15,34,20,31,10,25,14,19,9,13,8,7,6};
    static int Take(ref ulong x) { unchecked { int i = DB[((x & (0UL - x)) * 0x03f79d71b4cb0a89UL) >> 58]; x &= x - 1; return i; } }

    static bool IsSidonPts(int[] pts, int len) {
        var seen = new bool[256];
        for (int i = 0; i < len; i++)
            for (int j = 0; j <= i; j++) {
                int s = pts[i] + pts[j];
                if (seen[s]) return false;
                seen[s] = true;
            }
        return true;
    }

    static bool IsSidonLocal(ulong mask, int[] U, int rSize) {
        int[] pts = new int[rSize];
        int k = 0;
        ulong t = mask;
        while (t != 0) {
            if (k == rSize) return false;
            pts[k++] = U[Take(ref t)];
        }
        return k == rSize && IsSidonPts(pts, rSize);
    }

    sealed class TenIndex {
        // 26-bit edge key: low 13 bits (0..12) | high 13 bits (69..81) -> 64M entries? No: 24-bit edge key!
        // Low 12 bits (points 0..11) + High 12 bits (points 70..81) -> 2^24 = 16,777,216 direct-array buckets (64 MB offset table, ZERO hash-table overhead!!)!
        // Middle 58 bits (points 12..69) fit inside a single uint64!
        public readonly int[] Offsets = new int[(1 << 24) + 1];
        public readonly ulong[] Mids = new ulong[CATALOG_TEN82];

        public static int Edge24(ulong lo, uint hi) {
            return (int)(lo & 0xFFFUL) | (int)(((hi >> 6) & 0xFFFU) << 12);
        }
        public static ulong Mid58(ulong lo, uint hi) {
            return (lo >> 12) | ((ulong)(hi & 0x3FU) << 52);
        }

        public void Load(string path) {
            var fi = new FileInfo(path);
            if (!fi.Exists || fi.Length != (long)CATALOG_TEN82 * 12L)
                throw new InvalidDataException("unexpected ten82.bin size: " + (fi.Exists ? fi.Length : -1));
            byte[] buf = new byte[1 << 20];
            // Pass 1: count bucket sizes
            using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20)) {
                long rem = fi.Length;
                int carry = 0;
                while (rem > 0) {
                    int rd = fs.Read(buf, carry, (int)Math.Min(buf.Length - carry, rem));
                    if (rd <= 0) throw new EndOfStreamException();
                    rem -= rd;
                    int total = carry + rd;
                    int lim = (total / 12) * 12;
                    for (int p = 0; p < lim; p += 12) {
                        ulong lo = BitConverter.ToUInt64(buf, p);
                        uint hi = BitConverter.ToUInt32(buf, p + 8);
                        Offsets[Edge24(lo, hi) + 1]++;
                    }
                    carry = total - lim;
                    if (carry > 0) Buffer.BlockCopy(buf, lim, buf, 0, carry);
                }
            }
            for (int i = 1; i <= (1 << 24); i++) Offsets[i] += Offsets[i - 1];
            if (Offsets[1 << 24] != CATALOG_TEN82) throw new InvalidDataException("count mismatch");

            int[] cur = (int[])Offsets.Clone();
            using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20)) {
                long rem = fi.Length;
                int carry = 0;
                while (rem > 0) {
                    int rd = fs.Read(buf, carry, (int)Math.Min(buf.Length - carry, rem));
                    if (rd <= 0) throw new EndOfStreamException();
                    rem -= rd;
                    int total = carry + rd;
                    int lim = (total / 12) * 12;
                    for (int p = 0; p < lim; p += 12) {
                        ulong lo = BitConverter.ToUInt64(buf, p);
                        uint hi = BitConverter.ToUInt32(buf, p + 8);
                        int e = Edge24(lo, hi);
                        Mids[cur[e]++] = Mid58(lo, hi);
                    }
                    carry = total - lim;
                    if (carry > 0) Buffer.BlockCopy(buf, lim, buf, 0, carry);
                }
            }
        }

        public List<ulong> ExtractRows60(ulong usedLo, uint usedHi, out int[] uPts1Based) {
            ulong freeLo = ~usedLo;
            uint freeHi = (~usedHi) & ((1U << 18) - 1U);
            uPts1Based = new int[60];
            int[] coord = new int[60];
            int q = 0;
            for (int p = 0; p < 82; p++) {
                bool isFree = p < 64 ? ((freeLo >> p) & 1UL) != 0 : ((freeHi >> (p - 64)) & 1U) != 0;
                if (isFree) { coord[q] = p; uPts1Based[q] = p + 1; q++; }
            }
            if (q != 60) throw new ArgumentException("fixed sets do not leave 60 points");

            // 11-byte LUT to pack 82-bit mask to 60-bit mask in O(1)
            ulong[,] lut = new ulong[11, 256];
            for (int i = 0; i < 60; i++) lut[coord[i] >> 3, 1 << (coord[i] & 7)] = 1UL << i;
            for (int b = 0; b < 11; b++)
                for (int m = 1; m < 256; m++)
                    lut[b, m] = lut[b, m & -m] | lut[b, m & (m - 1)];

            int freeEdge = Edge24(freeLo, freeHi);
            ulong usedMid = Mid58(usedLo, usedHi);
            var res = new List<ulong>(160000);

            for (int sub = freeEdge; ; sub = (sub - 1) & freeEdge) {
                int st = Offsets[sub], en = Offsets[sub + 1];
                ulong eLo = (ulong)(sub & 0xFFF);
                uint eHiTop = (uint)((sub >> 12) & 0xFFF) << 6;
                for (int idx = st; idx < en; idx++) {
                    ulong mid = Mids[idx];
                    if ((mid & usedMid) != 0) continue;
                    ulong lo = eLo | (mid << 12);
                    uint hi = eHiTop | (uint)(mid >> 52);
                    ulong packed =
                        lut[0, (int)(lo & 0xFF)] |
                        lut[1, (int)((lo >> 8) & 0xFF)] |
                        lut[2, (int)((lo >> 16) & 0xFF)] |
                        lut[3, (int)((lo >> 24) & 0xFF)] |
                        lut[4, (int)((lo >> 32) & 0xFF)] |
                        lut[5, (int)((lo >> 40) & 0xFF)] |
                        lut[6, (int)((lo >> 48) & 0xFF)] |
                        lut[7, (int)((lo >> 56) & 0xFF)] |
                        lut[8, (int)(hi & 0xFF)] |
                        lut[9, (int)((hi >> 8) & 0xFF)] |
                        lut[10, (int)((hi >> 16) & 0xFF)];
                    res.Add(packed);
                }
                if (sub == 0) break;
            }
            return res;
        }
    }

    sealed class BudgetStop : Exception {}

    public sealed class SolveStats {
        public string Status;
        public int RootRows;
        public int BestM;
        public long D0, D1Pairs, D2, D3Plus, Leaves, Scans;
        public long TotalNodes { get { return D0 + D1Pairs + D2 + D3Plus; } }
        public ulong[] WitnessMasks;
    }

    // Generic solver for partitioning `nU` local points (nU = kGoal * rSize, nU <= 60) into `kGoal` disjoint rows of size `rSize`
    public static SolveStats SolveExact(
        IList<ulong> rawRows,
        int[] uPts1Based,
        int kGoal,
        int rSize,
        long nodeLimit,
        Stopwatch globalClock,
        double globalDeadlineSec)
    {
        int nU = uPts1Based.Length;
        if (nU != kGoal * rSize) throw new ArgumentException("nU != kGoal * rSize");
        ulong allMask = nU == 64 ? ulong.MaxValue : ((1UL << nU) - 1UL);
        var st = new SolveStats { RootRows = rawRows.Count };
        if (rawRows.Count < kGoal) { st.Status = "exhausted"; return st; }

        ulong unionAll = 0;
        int[] deg = new int[nU];
        for (int i = 0; i < rawRows.Count; i++) {
            ulong r = rawRows[i];
            unionAll |= r;
            ulong t = r;
            while (t != 0) deg[Take(ref t)]++;
        }
        if ((unionAll & allMask) != allMask) { st.Status = "exhausted"; return st; }

        int[] bestQ = new int[nU];
        int bestM = 0;
        long bestEst = long.MaxValue;

        Action<int[]> tryPrice = (q) => {
            int M = 0, maxQ = 0;
            for (int p = 0; p < nU; p++) { M += q[p]; if (q[p] > maxQ) maxQ = q[p]; }
            int maxRowW = rSize * maxQ;
            long[] cnt = new long[maxRowW + 1];
            for (int i = 0; i < rawRows.Count; i++) {
                ulong t = rawRows[i]; int w = 0;
                while (t != 0) w += q[Take(ref t)];
                cnt[w]++;
            }
            long[] pref = new long[maxRowW + 1];
            long run = 0;
            for (int w = 0; w <= maxRowW; w++) { run += cnt[w]; pref[w] = run; }

            long est = 0;
            if (kGoal >= 2) {
                for (int w0 = 0; kGoal * w0 <= M && w0 <= maxRowW; w0++) {
                    if (cnt[w0] == 0) continue;
                    for (int w1 = w0; w0 + (kGoal - 1) * w1 <= M && w1 <= maxRowW; w1++) {
                        if (cnt[w1] == 0) continue;
                        long pairs = (w1 == w0) ? cnt[w0] * (cnt[w0] - 1) / 2 : cnt[w0] * cnt[w1];
                        int maxFut = Math.Min(maxRowW, M - w0 - Math.Max(0, kGoal - 2) * w1);
                        long scanLen = maxFut >= 0 ? Math.Max(1L, pref[maxFut]) : 1L;
                        if (pairs > 0 && pairs > bestEst / scanLen) return;
                        est += pairs * scanLen;
                        if (est >= bestEst) return;
                    }
                }
            }
            if (est < bestEst) { bestEst = est; bestM = M; Array.Copy(q, bestQ, nU); }
        };

        tryPrice(new int[nU]); // fallback uniform 0
        int minD = deg.Min(), maxD = deg.Max();
        if (maxD > minD) {
            foreach (double gamma in new[] { 0.8, 1.2, 1.6, 2.2, 3.0, 4.0 }) {
                int[] q = new int[nU];
                for (int p = 0; p < nU; p++)
                    q[p] = (int)Math.Round(64.0 * Math.Pow((double)(deg[p] - minD) / (maxD - minD), gamma));
                tryPrice(q);
            }
        }
        int[] heavy = Enumerable.Range(0, nU).OrderByDescending(p => deg[p]).ToArray();
        for (int m = Math.Max(1, nU / 4); m <= (3 * nU) / 5; m += Math.Max(1, nU / 15)) {
            int[] q = new int[nU];
            for (int k = 0; k < m; k++) q[heavy[k]] = 1;
            tryPrice(q);
        }
        st.BestM = bestM;

        int maxPossibleW = rSize * bestQ.Max();
        var byW = new List<ulong>[maxPossibleW + 1];
        for (int w = 0; w <= maxPossibleW; w++) byW[w] = new List<ulong>();
        for (int i = 0; i < rawRows.Count; i++) {
            ulong r = rawRows[i];
            ulong t = r; int w = 0;
            while (t != 0) w += bestQ[Take(ref t)];
            byW[w].Add(r);
        }

        ulong[] rows = new ulong[rawRows.Count];
        int[] rowW = new int[rawRows.Count];
        int pos = 0;
        for (int w = 0; w <= maxPossibleW; w++)
            foreach (ulong r in byW[w]) { rows[pos] = r; rowW[pos] = w; pos++; }

        ulong[][] buf = new ulong[kGoal + 1][];
        int[][] bufW = new int[kGoal + 1][];
        for (int d = 0; d <= kGoal; d++) {
            buf[d] = new ulong[rows.Length];
            bufW[d] = new int[rows.Length];
        }
        Array.Copy(rows, buf[0], rows.Length);
        Array.Copy(rowW, bufW[0], rows.Length);

        ulong[] chosen = new ulong[kGoal];

        Func<ulong, int, int, int, bool, bool> dfs = null;
        dfs = (free, k, remH, len, ordered) => {
            if (len < k) return false;
            int depth = kGoal - k;
            var cand = buf[depth];
            var candW = bufW[depth];

            if (k == 1) {
                st.D3Plus++;
                for (int i = 0; i < len; i++) {
                    if (cand[i] == free) { chosen[depth] = free; return true; }
                }
                return false;
            }

            if (k == 2) {
                st.D3Plus++;
                if ((st.TotalNodes & 255) == 0) {
                    if (st.TotalNodes > nodeLimit) throw new BudgetStop();
                    if (globalClock != null && globalClock.Elapsed.TotalSeconds >= globalDeadlineSec) throw new BudgetStop();
                }
                ulong u = 0;
                for (int i = 0; i < len; i++) u |= cand[i];
                if ((u & free) != free) return false;
                if (ordered) {
                    for (int i = 0; i < len; i++) {
                        if (2 * candW[i] > remH) break;
                        ulong r = cand[i];
                        ulong tail = free ^ r;
                        st.Leaves++;
                        if (IsSidonLocal(tail, uPts1Based, rSize)) {
                            chosen[depth] = r; chosen[depth + 1] = tail; return true;
                        }
                    }
                    return false;
                } else {
                    ulong pbit = free & (0UL - free);
                    for (int i = 0; i < len; i++) {
                        ulong r = cand[i];
                        if ((r & pbit) != 0) {
                            ulong tail = free ^ r;
                            st.Leaves++;
                            if (IsSidonLocal(tail, uPts1Based, rSize)) {
                                chosen[depth] = r; chosen[depth + 1] = tail; return true;
                            }
                        }
                    }
                    return false;
                }
            }

            if (depth == 0) st.D0++;
            else if (depth == 1) st.D1Pairs++;
            else if (depth == 2) st.D2++;
            else st.D3Plus++;

            if ((st.TotalNodes & 255) == 0) {
                if (st.TotalNodes > nodeLimit) throw new BudgetStop();
                if (globalClock != null && globalClock.Elapsed.TotalSeconds >= globalDeadlineSec) throw new BudgetStop();
            }

            int[] pdeg = new int[nU];
            ulong cov = 0;
            for (int i = 0; i < len; i++) {
                ulong r = cand[i];
                cov |= r;
                ulong t = r;
                while (t != 0) pdeg[Take(ref t)]++;
            }
            if ((cov & free) != free) return false;

            int mrvPt = -1, mrvDeg = int.MaxValue;
            ulong tf = free;
            while (tf != 0) {
                int p = Take(ref tf);
                if (pdeg[p] < mrvDeg) { mrvDeg = pdeg[p]; mrvPt = p; if (mrvDeg <= 1) break; }
            }
            if (mrvDeg == 0) return false;

            int ordCount = int.MaxValue;
            if (ordered) {
                ordCount = 0;
                int maxStart = len - (k - 1);
                while (ordCount < maxStart && candW[ordCount] + (k - 1) * candW[ordCount + 1] <= remH) ordCount++;
                if (ordCount == 0) return false;
            }

            var nxt = buf[depth + 1];
            var nxtW = bufW[depth + 1];

            // Force order-statistic prefix at top two levels (depth 0 and depth 1 when kGoal>=5), and whenever ordCount <= mrvDeg!
            bool useOrder = ordered && (depth <= 1 && kGoal >= 5 || ordCount <= mrvDeg);
            if (useOrder) {
                for (int i = 0; i < ordCount; i++) {
                    if (i + 1 >= len) break;
                    if ((i & 127) == 0 && globalClock != null && globalClock.Elapsed.TotalSeconds >= globalDeadlineSec)
                        throw new BudgetStop();
                    ulong r = cand[i];
                    int w = candW[i];
                    int remNext = remH - w;
                    int minNextW = candW[i + 1];
                    if ((k - 1) * minNextW > remNext) break;
                    int maxFutureW = remNext - (k - 2) * minNextW;
                    int nlen = 0;
                    ulong covNext = 0;
                    for (int j = i + 1; j < len; j++) {
                        int wj = candW[j];
                        if (wj > maxFutureW) { st.Scans += (j - (i + 1)); break; }
                        ulong s = cand[j];
                        if ((r & s) == 0) { nxt[nlen] = s; nxtW[nlen] = wj; nlen++; covNext |= s; }
                        if (j == len - 1) st.Scans += (len - (i + 1));
                    }
                    ulong freeNext = free ^ r;
                    if (nlen >= k - 1 && (covNext & freeNext) == freeNext) {
                        chosen[depth] = r;
                        if (dfs(freeNext, k - 1, remNext, nlen, true)) return true;
                    }
                }
                return false;
            } else {
                ulong pbit = 1UL << mrvPt;
                int minCandW = candW[0];
                for (int i = 0; i < len; i++) {
                    ulong r = cand[i];
                    if ((r & pbit) == 0) continue;
                    int w = candW[i];
                    int remNext = remH - w;
                    if ((k - 1) * minCandW > remNext) continue;
                    int maxFutureW = remNext - (k - 2) * minCandW;
                    int nlen = 0;
                    ulong covNext = 0;
                    for (int j = 0; j < len; j++) {
                        int wj = candW[j];
                        if (wj > maxFutureW) { st.Scans += j; break; }
                        ulong s = cand[j];
                        if ((r & s) == 0) { nxt[nlen] = s; nxtW[nlen] = wj; nlen++; covNext |= s; }
                        if (j == len - 1) st.Scans += len;
                    }
                    ulong freeNext = free ^ r;
                    if (nlen >= k - 1 && (covNext & freeNext) == freeNext) {
                        chosen[depth] = r;
                        if (dfs(freeNext, k - 1, remNext, nlen, false)) return true;
                    }
                }
                return false;
            }
        };

        try {
            bool ok = dfs(allMask, kGoal, bestM, rows.Length, true);
            st.Status = ok ? "witness" : "exhausted";
            if (ok) st.WitnessMasks = chosen;
        } catch (BudgetStop) {
            st.Status = "budget";
        }
        return st;
    }

    static void Selftest() {
        // 1. Exhaustive positive & negative small controls against brute-force coloring on k in {2,3,4,6}, r in {2,3,4}
        int tests = 0, satCount = 0;
        var cases = new[] {
            Tuple.Create(new[]{1,2,3,4,5,6,7}, 2, 3),        // subset of [7] -> wait 6 pts: {1,2,3,4,5,6} into 2x3: {1,2,5}+{3,4,6}? 3+6=9,3+4=7,4+6=10,6,8,12 -> SAT!
            Tuple.Create(new[]{1,2,3,4,5,6}, 2, 3),
            Tuple.Create(new[]{1,2,3,4,5,6,7,8}, 2, 4),      // SR(2)=8 -> UNSAT!
            Tuple.Create(new[]{1,2,4,5,8,10}, 3, 2),         // 3x2 -> SAT!
            Tuple.Create(new[]{1,2,3,4,5,6,7,8,9,10,11,12}, 3, 4), // [12] into 3x4 -> SAT!
            Tuple.Create(new[]{1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}, 3, 5), // SR(3)=15 -> UNSAT!
            Tuple.Create(new[]{1,2,3,4,5,6,7,8,9,10,11,12}, 6, 2), // 6x2 -> SAT!
            Tuple.Create(new[]{1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18}, 6, 3), // [18] into 6x3 -> SAT!
        };
        foreach (var tc in cases) {
            int[] U = tc.Item1;
            int kGoal = tc.Item2, rSize = tc.Item3;
            if (U.Length != kGoal * rSize) continue;
            // Enumerate all rSize-element Sidon subsets of U
            var rows = new List<ulong>();
            int n = U.Length;
            for (ulong m = 1; m < (1UL << n); m++) {
                if (Pop(m) == rSize && IsSidonLocal(m, U, rSize)) rows.Add(m);
            }
            // Brute-force reference
            bool brute = BrutePartition((1UL << n) - 1UL, kGoal, rows);
            var res = SolveExact(rows, U, kGoal, rSize, long.MaxValue, null, 0);
            if ((res.Status == "witness") != brute)
                throw new Exception("Selftest mismatch on n=" + n + " k=" + kGoal + " r=" + rSize + ": got " + res.Status + " expected " + brute);
            if (res.Status == "witness") {
                satCount++;
                ulong cov = 0;
                foreach (ulong rm in res.WitnessMasks) {
                    if ((cov & rm) != 0 || !IsSidonLocal(rm, U, rSize)) throw new Exception("Invalid witness in selftest");
                    cov |= rm;
                }
                if (cov != (1UL << n) - 1UL) throw new Exception("Incomplete cover in selftest");
            }
            tests++;
        }

        // 2. Synthetic [82] 11^2 10^6 positive control!
        // Build 6 disjoint 10-element Sidon subsets inside [1..82] (e.g. from xiu80's first 6 classes, which are 6 disjoint 10-element Sidon sets in [1..80]!),
        // plus 5,000 random distractor 10-subsets of those 60 points? Better: enumerate ALL Sidon 10-subsets of those 60 points? Wait: enumerating all Sidon 10-subsets of 60 points takes ~4s; instead take the 6 real xiu80 classes + 4,000 real Sidon 10-subsets of those 60 points and verify witness recovery!
        int[][] xiu6 = new[] {
            new[]{18,20,32,39,47,50,63,67,72,73},
            new[]{11,12,17,21,34,37,45,52,64,66},
            new[]{8,10,19,25,26,46,49,54,68,80},
            new[]{6,9,16,27,35,40,60,62,76,77},
            new[]{5,7,15,22,28,31,56,70,74,75},
            new[]{4,13,36,38,42,43,55,58,69,79}
        };
        int[] u60 = xiu6.SelectMany(g => g).OrderBy(x => x).ToArray();
        if (u60.Length != 60 || u60.Distinct().Count() != 60) throw new Exception("bad xiu6");
        var posMap = new Dictionary<int, int>();
        for (int i = 0; i < 60; i++) posMap[u60[i]] = i;
        var synRows = new HashSet<ulong>();
        foreach (var g in xiu6) {
            if (!IsSidonPts(g, 10)) throw new Exception("xiu6 not Sidon");
            ulong m = 0;
            foreach (int x in g) m |= 1UL << posMap[x];
            synRows.Add(m);
        }
        // Add greedy valid Sidon 10-subsets of u60 as distractors
        var rng = new Random(12345);
        for (int trial = 0; trial < 8000 && synRows.Count < 2500; trial++) {
            int[] perm = u60.OrderBy(_ => rng.Next()).ToArray();
            var picked = new List<int>(10);
            var sums = new bool[200];
            foreach (int x in perm) {
                bool ok = !sums[2 * x];
                for (int i = 0; i < picked.Count && ok; i++) if (sums[picked[i] + x]) ok = false;
                if (ok) {
                    sums[2 * x] = true;
                    for (int i = 0; i < picked.Count; i++) sums[picked[i] + x] = true;
                    picked.Add(x);
                    if (picked.Count == 10) break;
                }
            }
            if (picked.Count == 10) {
                ulong m = 0;
                foreach (int x in picked) m |= 1UL << posMap[x];
                synRows.Add(m);
            }
        }
        var synRes = SolveExact(synRows.ToList(), u60, 6, 10, long.MaxValue, null, 0);
        if (synRes.Status != "witness") throw new Exception("Failed synthetic 60-point 6x10 positive control!");
        ulong synCov = 0;
        foreach (ulong rm in synRes.WitnessMasks) {
            if ((synCov & rm) != 0 || !IsSidonLocal(rm, u60, 10)) throw new Exception("Bad 60-pt witness");
            synCov |= rm;
        }
        if (synCov != ALL60) throw new Exception("Incomplete 60-pt cover");

        // 3. Budget stop test
        var budRes = SolveExact(synRows.ToList(), u60, 6, 10, 0, null, 0);
        // With nodeLimit=0, if it needs >255 nodes it triggers budget (or finds witness immediately)
        if (budRes.Status != "witness" && budRes.Status != "budget") throw new Exception("Bad budget status");

        Console.WriteLine("selftest=PASS small_cases=" + tests + " sat=" + satCount + " syn60_rows=" + synRows.Count + " syn60_status=" + synRes.Status);
    }

    static bool BrutePartition(ulong rem, int k, List<ulong> rows) {
        if (k == 0) return rem == 0;
        ulong lowBit = rem & (0UL - rem);
        foreach (ulong r in rows) {
            if ((r & lowBit) != 0 && (r & rem) == r) {
                if (BrutePartition(rem ^ r, k - 1, rows)) return true;
            }
        }
        return false;
    }

    static void ParseFixed82(string spec, out ulong lo, out uint hi, out int[][] groups) {
        lo = 0; hi = 0;
        var parts = spec.Split('/');
        if (parts.Length != 2) throw new ArgumentException("expected 2 fixed 11-classes");
        groups = new int[2][];
        for (int g = 0; g < 2; g++) {
            int[] pts = parts[g].Split(',').Select(int.Parse).OrderBy(x => x).ToArray();
            if (pts.Length != 11 || !IsSidonPts(pts, 11)) throw new ArgumentException("invalid fixed 11-class");
            groups[g] = pts;
            foreach (int x in pts) {
                if (x < 1 || x > 82) throw new ArgumentException("point out of [1..82]");
                int p = x - 1;
                if (p < 64) {
                    if (((lo >> p) & 1UL) != 0) throw new ArgumentException("overlapping fixed classes");
                    lo |= 1UL << p;
                } else {
                    if (((hi >> (p - 64)) & 1U) != 0) throw new ArgumentException("overlapping fixed classes");
                    hi |= 1U << (p - 64);
                }
            }
        }
    }

    static int[] DecodeMask(ulong mask, int[] uPts1Based) {
        var res = new List<int>(10);
        ulong t = mask;
        while (t != 0) res.Add(uPts1Based[Take(ref t)]);
        res.Sort();
        return res.ToArray();
    }

    public static int Main(string[] args) {
        if (args.Length == 1 && args[0] == "--selftest") {
            Selftest();
            return 0;
        }
        if (args.Length != 6) {
            Console.Error.WriteLine("usage: Packing.exe ten82.bin manifest.tsv seconds_budget node_limit_per_case results.tsv witness.json");
            return 2;
        }
        string tenPath = args[0], manifestPath = args[1], outPath = args[4], witnessPath = args[5];
        double secBudget = double.Parse(args[2], CultureInfo.InvariantCulture);
        long nodeLimit = long.Parse(args[3], CultureInfo.InvariantCulture);
        if (File.Exists(outPath) || File.Exists(witnessPath))
            throw new ArgumentException("output or witness path already exists");

        var globalSw = Stopwatch.StartNew();
        var ix = new TenIndex();
        ix.Load(tenPath);
        double indexSec = globalSw.Elapsed.TotalSeconds;
        Console.WriteLine("index_loaded_s=" + indexSec.ToString("F3", CultureInfo.InvariantCulture));

        int tried = 0, exhausted = 0, budgeted = 0;
        using (var writer = new StreamWriter(outPath, false)) {
            writer.WriteLine("case\tstatus\troot_tens\tbest_M\td0\td1_pairs\td2\td3_plus\ttotal_nodes\tleaves\tscans\textract_s\tsolve_s\twall_s");
            foreach (string rawLine in File.ReadLines(manifestPath)) {
                string line = rawLine.Trim();
                if (line.Length == 0 || line[0] == '#') continue;
                if (globalSw.Elapsed.TotalSeconds >= secBudget) break;

                var cols = line.Split('\t');
                if (cols.Length != 5 || cols[1] != "82" || cols[2] != "11,11,10,10,10,10,10,10")
                    throw new ArgumentException("bad manifest row: " + line);

                ulong usedLo; uint usedHi; int[][] fixedGroups;
                ParseFixed82(cols[3], out usedLo, out usedHi, out fixedGroups);

                var caseSw = Stopwatch.StartNew();
                int[] uPts;
                var rows = ix.ExtractRows60(usedLo, usedHi, out uPts);
                double extS = caseSw.Elapsed.TotalSeconds;

                var solveSw = Stopwatch.StartNew();
                var st = SolveExact(rows, uPts, 6, 10, nodeLimit, globalSw, secBudget);
                double slvS = solveSw.Elapsed.TotalSeconds;
                double wallS = caseSw.Elapsed.TotalSeconds;

                tried++;
                if (st.Status == "exhausted") exhausted++;
                else if (st.Status == "budget") budgeted++;

                writer.WriteLine(string.Join("\t", new[] {
                    cols[0], st.Status, st.RootRows.ToString(), st.BestM.ToString(),
                    st.D0.ToString(), st.D1Pairs.ToString(), st.D2.ToString(), st.D3Plus.ToString(),
                    st.TotalNodes.ToString(), st.Leaves.ToString(), st.Scans.ToString(),
                    extS.ToString("F4", CultureInfo.InvariantCulture),
                    slvS.ToString("F4", CultureInfo.InvariantCulture),
                    wallS.ToString("F4", CultureInfo.InvariantCulture)
                }));
                writer.Flush();

                if (st.Status == "witness") {
                    var all8 = new List<int[]>();
                    all8.Add(fixedGroups[0]);
                    all8.Add(fixedGroups[1]);
                    foreach (ulong rm in st.WitnessMasks) {
                        int[] g = DecodeMask(rm, uPts);
                        if (g.Length != 10 || !IsSidonPts(g, 10)) throw new InvalidOperationException("witness verification failed");
                        all8.Add(g);
                    }
                    var covered = new HashSet<int>(all8.SelectMany(g => g));
                    if (covered.Count != 82 || covered.Min() != 1 || covered.Max() != 82)
                        throw new InvalidOperationException("witness coverage failed");
                    string json = "[\n  " + string.Join(",\n  ", all8.Select(g => "[" + string.Join(",", g) + "]")) + "\n]\n";
                    File.WriteAllText(witnessPath, json);
                    Console.WriteLine("WITNESS_FOUND case=" + cols[0] + " path=" + witnessPath);
                    return 0;
                }
            }
        }
        Console.WriteLine("summary tried={0} exhausted={1} budget={2} total_wall_s={3:F3}",
            tried, exhausted, budgeted, globalSw.Elapsed.TotalSeconds);
        return 0;
    }
}
