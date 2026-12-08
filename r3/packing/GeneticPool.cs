// Fast C# pooled cross-partition genetic recombination + exact cover solver for [82] (esp. 11^2 10^6).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;

struct Mask82 : IEquatable<Mask82> {
    public ulong lo;
    public uint hi;
    public Mask82(ulong l, uint h) { lo = l; hi = h; }
    public static Mask82 Bit(int x) { return x < 64 ? new Mask82(1UL << x, 0) : new Mask82(0, 1U << (x - 64)); }
    public bool Has(int x) { return x < 64 ? ((lo >> x) & 1) != 0 : ((hi >> (x - 64)) & 1) != 0; }
    public Mask82 Or(Mask82 b) { return new Mask82(lo | b.lo, hi | b.hi); }
    public Mask82 Xor(Mask82 b) { return new Mask82(lo ^ b.lo, hi ^ b.hi); }
    public bool Disjoint(Mask82 b) { return ((lo & b.lo) | (hi & b.hi)) == 0; }
    public bool Empty { get { return (lo | hi) == 0; } }
    public bool Equals(Mask82 b) { return lo == b.lo && hi == b.hi; }
    public override bool Equals(object o) { return o is Mask82 && Equals((Mask82)o); }
    public override int GetHashCode() { unchecked { return (int)(lo ^ (lo >> 32) ^ hi); } }
    public static int Pop(ulong x) {
        unchecked {
            x -= (x >> 1) & 0x5555555555555555UL;
            x = (x & 0x3333333333333333UL) + ((x >> 2) & 0x3333333333333333UL);
            return (int)((((x + (x >> 4)) & 0x0f0f0f0f0f0f0f0fUL) * 0x0101010101010101UL) >> 56);
        }
    }
    static readonly int[] DB = {0,1,48,2,57,49,28,3,61,58,50,42,38,29,17,4,62,55,59,36,53,51,43,22,45,39,33,30,24,18,12,5,63,47,56,27,60,41,37,16,54,35,52,21,44,32,23,11,46,26,40,15,34,20,31,10,25,14,19,9,13,8,7,6};
    public static int Take(ref ulong x) { unchecked { int i = DB[((x & (0UL - x)) * 0x03f79d71b4cb0a89UL) >> 58]; x &= x - 1; return i; } }
    public int Count { get { return Pop(lo) + Pop(hi); } }
    public int[] Points1Based() {
        var r = new int[Count]; int k = 0;
        ulong a = lo; while (a != 0) r[k++] = 1 + Take(ref a);
        ulong b = hi; while (b != 0) r[k++] = 65 + Take(ref b);
        return r;
    }
}

static class GeneticPool {
    static bool IsSidon(int[] p) {
        var s = new bool[200];
        for (int i = 0; i < p.Length; i++)
            for (int j = 0; j <= i; j++) {
                int v = p[i] + p[j];
                if (s[v]) return false;
                s[v] = true;
            }
        return true;
    }

    static void AddMorphs(int[] g, int maxDrop, int minSz, int maxSz, HashSet<Mask82> pool) {
        int m = g.Length;
        var cores = new HashSet<Mask82>();
        Action<int, int, List<int>> pick = null;
        pick = (idx, left, cur) => {
            if (left == 0) {
                int mn = cur[0], sp = cur[cur.Count - 1] - mn;
                var r0 = cur.Select(x => x - mn).ToArray();
                var r1 = cur.Select(x => sp - (x - mn)).OrderBy(x => x).ToArray();
                foreach (var r in new[] { r0, r1 }) {
                    for (int s = 0; s < 82 - sp; s++) {
                        Mask82 mk = new Mask82(0, 0);
                        foreach (int v in r) mk = mk.Or(Mask82.Bit(s + v));
                        cores.Add(mk);
                    }
                }
                return;
            }
            for (int i = idx; i <= m - left; i++) {
                cur.Add(g[i]); pick(i + 1, left - 1, cur); cur.RemoveAt(cur.Count - 1);
            }
        };
        for (int d = 0; d <= maxDrop && m - d >= 1; d++) pick(0, m - d, new List<int>());

        foreach (var cm in cores) {
            int[] cpts = cm.Points1Based();
            int clen = cpts.Length;
            if (clen >= minSz && clen <= maxSz) pool.Add(cm);
            if (clen >= maxSz) continue;
            ulong dlo = 0, dhi = 0;
            for (int i = 0; i < clen; i++)
                for (int j = 0; j < i; j++) {
                    int diff = cpts[i] - cpts[j];
                    if (diff < 64) dlo |= 1UL << diff; else dhi |= 1UL << (diff - 64);
                }
            var cand = new List<int>();
            for (int x = 1; x <= 82; x++) if (!cm.Has(x - 1)) cand.Add(x);

            Action<Mask82, int[], ulong, ulong, List<int>> ext = null;
            ext = (curM, pts, dl, dh, alw) => {
                if (pts.Length >= minSz && pts.Length <= maxSz) pool.Add(curM);
                if (pts.Length == maxSz || pts.Length + alw.Count < minSz) return;
                var valid = new List<Tuple<int, ulong, ulong>>();
                foreach (int x in alw) {
                    ulong al = 0, ah = 0; bool ok = true;
                    for (int i = 0; i < pts.Length; i++) {
                        int df = Math.Abs(x - pts[i]);
                        if (df < 64) { ulong b = 1UL << df; if (((dl | al) & b) != 0) { ok = false; break; } al |= b; }
                        else { ulong b = 1UL << (df - 64); if (((dh | ah) & b) != 0) { ok = false; break; } ah |= b; }
                    }
                    if (ok) valid.Add(Tuple.Create(x, al, ah));
                }
                for (int i = 0; i < valid.Count; i++) {
                    if (pts.Length + 1 + (valid.Count - 1 - i) < minSz) break;
                    int x = valid[i].Item1;
                    var npts = new int[pts.Length + 1];
                    Array.Copy(pts, npts, pts.Length); npts[pts.Length] = x;
                    var rest = new List<int>(valid.Count - 1 - i);
                    for (int j = i + 1; j < valid.Count; j++) rest.Add(valid[j].Item1);
                    ext(curM.Or(Mask82.Bit(x - 1)), npts, dl | valid[i].Item2, dh | valid[i].Item3, rest);
                }
            };
            ext(cm, cpts, dlo, dhi, cand);
        }
    }

    static List<int[]> LoadSeedGroups(string tsvPath) {
        var res = new List<int[]>();
        foreach (var line in File.ReadLines(tsvPath)) {
            if (string.IsNullOrWhiteSpace(line)) continue;
            res.Add(line.Trim().Split(',').Select(int.Parse).OrderBy(x => x).ToArray());
        }
        return res;
    }

    public static int Main(string[] args) {
        // Usage: GeneticPool.exe seeds_groups.txt maxDrop profile(t2|t3) nodeLimit
        string seedFile = args[0];
        int maxDrop = int.Parse(args[1]);
        string prof = args[2];
        long nodeLimit = long.Parse(args[3]);

        var sw = Stopwatch.StartNew();
        var groups = LoadSeedGroups(seedFile);
        int minSz = prof == "t2" ? 10 : 9;
        var poolSet = new HashSet<Mask82>();
        foreach (var g in groups) AddMorphs(g, maxDrop, minSz, 11, poolSet);
        var rows = poolSet.OrderBy(r => r.lo).ThenBy(r => r.hi).ToArray();
        double genSec = sw.Elapsed.TotalSeconds;

        int words = (rows.Length + 63) / 64;
        var byPt = new ulong[82][];
        for (int p = 0; p < 82; p++) byPt[p] = new ulong[words];
        var bySz = new Dictionary<int, ulong[]>();
        foreach (int sz in new[] { 9, 10, 11 }) bySz[sz] = new ulong[words];
        var rowPts = new int[rows.Length][];
        var rowSz = new int[rows.Length];
        var lookup = new Dictionary<Mask82, int>(rows.Length);

        for (int i = 0; i < rows.Length; i++) {
            int w = i >> 6; ulong bit = 1UL << (i & 63);
            int[] pts = rows[i].Points1Based();
            for (int q = 0; q < pts.Length; q++) pts[q]--;
            rowPts[i] = pts;
            rowSz[i] = pts.Length;
            foreach (int p in pts) byPt[p][w] |= bit;
            bySz[pts.Length][w] |= bit;
            lookup[rows[i]] = i;
        }

        int[] need = new int[12];
        if (prof == "t2") { need[11] = 2; need[10] = 6; }
        else { need[11] = 3; need[10] = 4; need[9] = 1; }

        var stack = new ulong[8][];
        for (int d = 0; d < 8; d++) stack[d] = new ulong[words];
        for (int i = 0; i < rows.Length; i++) stack[0][i >> 6] |= 1UL << (i & 63);

        long nodes = 0;
        bool capped = false;
        var picked = new List<Mask82>();
        Mask82 full82 = new Mask82(ulong.MaxValue, (1U << 18) - 1);

        Func<Mask82, int, bool> solve = null;
        solve = (rem, depth) => {
            if (++nodes > nodeLimit) { capped = true; return false; }
            int left = 8 - depth;
            if (left == 1) {
                int sz = rem.Count;
                if (sz <= 11 && need[sz] > 0 && lookup.ContainsKey(rem)) {
                    picked.Add(rem); return true;
                }
                return false;
            }
            var alive = stack[depth];
            int best = int.MaxValue, pivot = -1;
            ulong ml = rem.lo, mh = rem.hi;
            while ((ml | mh) != 0) {
                int p = ml != 0 ? Mask82.Take(ref ml) : 64 + Mask82.Take(ref mh);
                int cnt = 0; var col = byPt[p];
                for (int w = 0; w < words && cnt < best; w++) cnt += Mask82.Pop(col[w] & alive[w]);
                if (cnt == 0) return false;
                if (cnt < best) { best = cnt; pivot = p; if (best == 1) break; }
            }
            var pcol = byPt[pivot];
            for (int w = 0; w < words; w++) {
                ulong opts = pcol[w] & alive[w];
                while (opts != 0) {
                    int i = (w << 6) + Mask82.Take(ref opts);
                    int sz = rowSz[i];
                    if (need[sz] == 0) continue;
                    Mask82 rmask = rows[i];
                    Mask82 rest = rem.Xor(rmask);
                    if (left == 2) {
                        int rsz = rest.Count;
                        if (rsz <= 11 && need[rsz] > (sz == rsz ? 1 : 0) && lookup.ContainsKey(rest)) {
                            picked.Add(rmask); picked.Add(rest); return true;
                        }
                        continue;
                    }
                    bool exh = (--need[sz] == 0);
                    var nxt = stack[depth + 1];
                    int[] pts = rowPts[i];
                    var szArr = bySz[sz];
                    for (int t = 0; t < words; t++) {
                        ulong ban = exh ? szArr[t] : 0UL;
                        for (int q = 0; q < pts.Length; q++) ban |= byPt[pts[q]][t];
                        nxt[t] = alive[t] & ~ban;
                    }
                    if (solve(rest, depth + 1)) { picked.Add(rmask); return true; }
                    need[sz]++;
                    if (capped) return false;
                }
            }
            return false;
        };

        sw.Restart();
        bool found = solve(full82, 0);
        double covSec = sw.Elapsed.TotalSeconds;
        Console.WriteLine("prof={0} maxDrop={1} poolRows={2} gen_s={3:F3} found={4} capped={5} nodes={6} cover_s={7:F3}",
            prof, maxDrop, rows.Length, genSec, found, capped, nodes, covSec);
        if (found) {
            foreach (var p in picked) if (!IsSidon(p.Points1Based())) throw new Exception("Not Sidon!");
            Console.WriteLine("WITNESS_JSON=[" + string.Join(",", picked.Select(p => "[" + string.Join(",", p.Points1Based()) + "]")) + "]");
        }
        return found ? 0 : 1;
    }
}
