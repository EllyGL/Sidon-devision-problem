// Exhaustive check: Sidon 8-partitions of [N] with >= T fixed disjoint 11-element classes.
// Independent of the authors' code. Integer Sidon (no modular reduction) everywhere.
// Usage: Four11.exe N T [maxRest] [shard nshards]   e.g. Four11.exe 82 4
//        Four11.exe control   (positive control on the public [81] partition)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;

static class P
{
    static readonly int[] G = { 0, 0, 1, 3, 6, 11, 17, 25, 34, 44, 55, 72, 85 }; // optimal Golomb length by marks
    static int N;

    // ---------- enumerate K-element Sidon subsets of a sorted point list ----------
    static void EnumSidon(int[] pts, int K, int forcedFirstIdx, Action<int[]> emit)
    {
        var cur = new int[K];
        var diff = new bool[200];
        int maxP = pts[pts.Length - 1];
        Rec(pts, K, 0, forcedFirstIdx < 0 ? 0 : forcedFirstIdx, forcedFirstIdx, cur, diff, maxP, emit);
    }
    static void Rec(int[] pts, int K, int j, int start, int forced, int[] cur, bool[] diff, int maxP, Action<int[]> emit)
    {
        if (j == K) { emit((int[])cur.Clone()); return; }
        int r = K - j; // marks still to choose, including this one
        int end = (j == 0 && forced >= 0) ? forced : pts.Length - r;
        for (int i = start; i <= end; i++)
        {
            int x = pts[i];
            if (x + G[r] > maxP) break; // x plus r-1 later marks form a ruler of r marks
            bool ok = true; int t;
            for (t = 0; t < j; t++) { int d = x - cur[t]; if (diff[d]) { ok = false; break; } diff[d] = true; }
            if (ok) { cur[j] = x; Rec(pts, K, j + 1, i + 1, forced, cur, diff, maxP, emit); }
            for (int u = 0; u < t; u++) diff[x - cur[u]] = false;
        }
    }

    static bool IsSidon(IList<int> s)
    {
        var seen = new HashSet<int>();
        for (int i = 0; i < s.Count; i++) for (int j = i; j < s.Count; j++) if (!seen.Add(s[i] + s[j])) return false;
        return true;
    }

    struct M { public ulong a, b; }
    static M Mask(int[] s) { M m = new M(); foreach (int x in s) { if (x < 64) m.a |= 1UL << x; else m.b |= 1UL << (x - 64); } return m; }
    static bool Disj(M x, M y) { return (x.a & y.a) == 0 && (x.b & y.b) == 0; }
    static bool In(M m, int x) { return x < 64 ? ((m.a >> x) & 1) != 0 : ((m.b >> (x - 64)) & 1) != 0; }

    // ---------- complete the rest of [N] (points R) into k Sidon classes of size <= maxS ----------
    static long nodes;
    static List<int[]> found;
    static bool SolveRest(int[] R, int k, int maxS)
    {
        found = null;
        var L = new List<int[]>(); // all maxS-subsets
        EnumSidon(R, maxS, -1, s => L.Add(s));
        var Lm = L.Select(Mask).ToArray();
        // profiles: nonincreasing size lists of length k, each <= maxS, sum |R|
        var profiles = new List<int[]>();
        Prof(new int[k], 0, R.Length, maxS, profiles);
        foreach (var pr in profiles)
        {
            int big = pr.Count(z => z == maxS);
            var chosen = new List<int[]>();
            if (PickBig(R, L, Lm, 0, big, pr.Skip(big).ToArray(), chosen, new M())) return true;
        }
        return false;
    }
    static void Prof(int[] cur, int i, int rem, int hi, List<int[]> outp)
    {
        int k = cur.Length;
        if (i == k) { if (rem == 0) outp.Add((int[])cur.Clone()); return; }
        for (int s = Math.Min(hi, rem); s >= 1; s--)
        { if (s * (k - i) < rem) break; cur[i] = s; Prof(cur, i + 1, rem - s, s, outp); }
    }
    static bool PickBig(int[] R, List<int[]> L, M[] Lm, int from, int need, int[] small, List<int[]> chosen, M used)
    {
        if (need == 0)
        {
            var rest = R.Where(x => !In(used, x)).ToArray();
            return SmallDfs(rest, small.ToList(), chosen);
        }
        for (int i = from; i < L.Count; i++)
        {
            if (!Disj(Lm[i], used)) continue;
            nodes++;
            chosen.Add(L[i]);
            M u = new M { a = used.a | Lm[i].a, b = used.b | Lm[i].b };
            if (PickBig(R, L, Lm, i + 1, need - 1, small, chosen, u)) return true;
            chosen.RemoveAt(chosen.Count - 1);
        }
        return false;
    }
    // classes of the remaining (smaller) sizes: the class containing min(rest) first
    static bool SmallDfs(int[] rest, List<int> sizes, List<int[]> chosen)
    {
        if (sizes.Count == 0) { if (rest.Length == 0) { found = new List<int[]>(chosen); return true; } return false; }
        if (sizes.Count == 1)
        {
            nodes++;
            if (rest.Length == sizes[0] && IsSidon(rest)) { chosen.Add(rest); found = new List<int[]>(chosen); return true; }
            return false;
        }
        foreach (int s in sizes.Distinct().ToList())
        {
            var cands = new List<int[]>();
            EnumSidon(rest, s, 0, c => cands.Add(c));
            var ns = new List<int>(sizes); ns.Remove(s);
            foreach (var c in cands)
            {
                nodes++;
                var cm = Mask(c);
                chosen.Add(c);
                if (SmallDfs(rest.Where(x => !In(cm, x)).ToArray(), ns, chosen)) return true;
                chosen.RemoveAt(chosen.Count - 1);
            }
        }
        return false;
    }

    static string J(IEnumerable<int[]> parts) { return "[" + string.Join(",", parts.Select(p => "[" + string.Join(",", p.OrderBy(x => x)) + "]")) + "]"; }

    static int Main(string[] args)
    {
        var sw = Stopwatch.StartNew();
        if (args[0] == "control")
        {
            // public [81] partition: fix its three 11-classes and the 10-class {2,...}; rest 38 points -> 10,9,9? (81-43=38 into 4)
            int[][] pub = {
                new[]{1,3,12,28,38,43,46,60,66,67,79}, new[]{2,26,27,29,35,47,58,63,73,77},
                new[]{4,14,18,21,33,34,39,61,70,72}, new[]{5,9,15,20,23,42,54,55,71,78,80},
                new[]{6,17,19,31,49,52,53,59,68,76}, new[]{7,8,11,16,30,37,48,50,65,75,81},
                new[]{10,24,32,41,44,45,51,69,74}, new[]{13,22,25,36,40,56,57,62,64} };
            N = 81;
            var fixedc = new[] { pub[0], pub[3], pub[5], pub[1] };
            var R = Enumerable.Range(1, N).Where(x => !fixedc.Any(c => c.Contains(x))).ToArray();
            bool ok = SolveRest(R, 4, 10);
            Console.WriteLine("control fixed 3x11+first 10-class, rest {0} pts: {1} nodes={2} t={3:F2}s", R.Length, ok ? "FOUND" : "NONE", nodes, sw.Elapsed.TotalSeconds);
            if (ok) Console.WriteLine("SOL " + J(fixedc.Concat(found)));
            return ok ? 0 : 1;
        }
        N = int.Parse(args[0]); int T = int.Parse(args[1]);
        int maxRest = args.Length > 2 ? int.Parse(args[2]) : 10;
        int shard = args.Length > 4 ? int.Parse(args[3]) : 0, nsh = args.Length > 4 ? int.Parse(args[4]) : 1;
        var all = Enumerable.Range(1, N).ToArray();
        var S11 = new List<int[]>();
        EnumSidon(all, 11, -1, s => S11.Add(s));
        var Mk = S11.Select(Mask).ToArray();
        int n = S11.Count;
        Console.WriteLine("N={0}: {1} Sidon 11-sets ({2:F1}s)", N, n, sw.Elapsed.TotalSeconds);
        var adj = new List<int>[n];
        for (int i = 0; i < n; i++) { adj[i] = new List<int>(); for (int j = i + 1; j < n; j++) if (Disj(Mk[i], Mk[j])) adj[i].Add(j); }
        // families of T, and count of families of T+1 (to justify maxRest)
        var fams = new List<int[]>(); long cntUp = 0;
        for (int i = 0; i < n; i++) foreach (int j in adj[i]) foreach (int k in adj[j])
        {
            if (!Disj(Mk[i], Mk[k])) continue;
            if (T == 3) { fams.Add(new[] { i, j, k }); continue; }
            foreach (int l in adj[k])
            {
                if (!Disj(Mk[i], Mk[l]) || !Disj(Mk[j], Mk[l])) continue;
                fams.Add(new[] { i, j, k, l });
                foreach (int m in adj[l]) if (Disj(Mk[i], Mk[m]) && Disj(Mk[j], Mk[m]) && Disj(Mk[k], Mk[m])) cntUp++;
            }
        }
        Console.WriteLine("families of {0} disjoint 11-sets: {1}; of {2}: {3}", T, fams.Count, T + 1, T == 4 ? cntUp.ToString() : "n/a");
        if (args.Length > 5 && args[5] == "ends")
        {
            // necessary: 1 and N both lie in fixed 11-classes (see README); keep one family per reflection pair
            var idx = new Dictionary<string, int>();
            for (int i = 0; i < n; i++) idx[string.Join(",", S11[i])] = i;
            var refl = new int[n];
            for (int i = 0; i < n; i++) refl[i] = idx[string.Join(",", S11[i].Select(x => N + 1 - x).OrderBy(x => x))];
            var keep = new List<int[]>();
            foreach (var fm in fams)
            {
                bool has1 = fm.Any(i => S11[i][0] == 1), hasN = fm.Any(i => S11[i][10] == N);
                if (!has1 || !hasN) continue;
                var a = fm.OrderBy(x => x).ToArray(); var b = fm.Select(x => refl[x]).OrderBy(x => x).ToArray();
                int c = 0; for (int t2 = 0; t2 < a.Length && c == 0; t2++) c = a[t2].CompareTo(b[t2]);
                if (c <= 0) keep.Add(fm);
            }
            fams = keep;
            Console.WriteLine("after ends filter + reflection: {0} families", fams.Count);
        }
        long done = 0, solved = 0;
        for (int f = shard; f < fams.Count; f += nsh)
        {
            var fixedc = fams[f].Select(i => S11[i]).ToArray();
            var R = all.Where(x => !fixedc.Any(c => c.Contains(x))).ToArray();
            if (SolveRest(R, 8 - T, maxRest))
            {
                solved++;
                string sol = J(fixedc.Concat(found));
                Console.WriteLine("SOL " + sol);
                File.AppendAllText("found_" + N + "_" + T + ".txt", sol + "\n");
            }
            done++;
            if (done % 500 == 0) Console.WriteLine("  {0}/{1} families, nodes={2}, {3:F0}s", done, fams.Count, nodes, sw.Elapsed.TotalSeconds);
        }
        Console.WriteLine("DONE N={0} T={1} maxRest={2}: {3} families checked, {4} completable, nodes={5}, {6:F1}s",
            N, T, maxRest, done, solved, nodes, sw.Elapsed.TotalSeconds);
        return 0;
    }
}
