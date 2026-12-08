"""Rigid and near-rigid per-class translation/reflection + core-extension search on [82]."""
from __future__ import annotations
import itertools as it
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from verify import check  # noqa: E402


def is_sidon_tuple(pts):
    seen = set()
    for i, a in enumerate(pts):
        for j in range(i + 1):
            s = a + pts[j]
            if s in seen:
                return False
            seen.add(s)
    return True


def mask_of(pts):
    return sum(1 << (x - 1) for x in pts)


def points_of(m):
    out = []
    while m:
        b = m & -m
        out.append(b.bit_length())
        m -= b
    return tuple(out)


def rigid_and_drop_candidates(group, n=82, max_drop=1, target_min_size=9, target_max_size=11):
    """For one original Sidon class `group`:
    1) Drop 0..max_drop elements from `group` to get a core.
    2) Take both the core ruler and its mirror reflection, and translate across [1..n].
    3) Extend the translated core by inserting 0..(target_max_size - |core|) points in [1..n]
       (Wait: to keep the catalog compact and structural, here we generate all translated/reflected
       cores, AND optionally 1-point extensions of rigid translates!)
    """
    cores = set()
    for drop in range(0, max_drop + 1):
        if len(group) - drop < 1:
            continue
        for sub in it.combinations(group, len(group) - drop):
            mn = min(sub)
            r0 = tuple(sorted(x - mn for x in sub))
            span = r0[-1]
            r1 = tuple(sorted(span - x for x in r0))
            for r in (r0, r1):
                for s in range(1, n - span + 1):
                    cores.add(mask_of(s + x for x in r))

    # Now collect valid Sidon sets of size in [target_min_size..target_max_size]
    # formed by adding up to (max_drop + 1) points to each translated/reflected core!
    out = set()
    for cm in sorted(cores):
        cpts = points_of(cm)
        clen = len(cpts)
        if target_min_size <= clen <= target_max_size:
            out.add(cm)
        if clen < target_max_size:
            # Precompute used positive differences and sums
            dmask = 0
            for i in range(clen):
                for j in range(i):
                    dmask |= 1 << (cpts[i] - cpts[j])
            # Valid single-point additions in [1..n]
            valid1 = []
            for x in range(1, n + 1):
                if (cm >> (x - 1)) & 1:
                    continue
                add = 0
                ok = True
                for y in cpts:
                    b = 1 << abs(x - y)
                    if b & (dmask | add):
                        ok = False
                        break
                    add |= b
                if ok:
                    valid1.append((x, add))
                    m1 = cm | (1 << (x - 1))
                    if target_min_size <= clen + 1 <= target_max_size:
                        out.add(m1)
            # If clen + 2 <= min(target_max_size, len(group) + 1) and max_drop >= 1:
            # allow 2-point additions when core dropped 1 element and grew by 2 (net +1 size, e.g. 9->10 or 10->11)
            if max_drop >= 1 and clen + 2 <= target_max_size and clen == len(group) - 1:
                for idx_a, (xa, add_a) in enumerate(valid1):
                    da = dmask | add_a
                    ma = cm | (1 << (xa - 1))
                    for xb, add_b in valid1[idx_a + 1 :]:
                        if add_b & add_a:
                            continue
                        b_ab = 1 << abs(xb - xa)
                        if b_ab & (da | add_b):
                            continue
                        m2 = ma | (1 << (xb - 1))
                        if target_min_size <= clen + 2 <= target_max_size:
                            out.add(m2)
    return sorted(out)


def exact_cover_by_class(n, class_rows, allowed_profiles=None, node_limit=2_000_000):
    """Exact cover of [1..n] picking at most 1 row from each class_rows[c] (8 classes total).
    Wait: every class c in 0..7 picks EXACTLY ONE row!
    Uses bitset Algorithm X over (n points + 8 class-choice columns).
    """
    k = len(class_rows)
    rows_all = []
    raw = [[] for _ in range(n + k)]
    for c, qs in enumerate(class_rows):
        for m in qs:
            if allowed_profiles is not None:
                sz = bin(m).count("1")
                if sz not in allowed_profiles:
                    continue
            i = len(rows_all)
            cols = tuple(x - 1 for x in points_of(m)) + (n + c,)
            rows_all.append((m, cols))
            for col in cols:
                raw[col].append(i)

    width = (len(rows_all) + 7) // 8

    def to_bitset(ids):
        a = bytearray(width)
        for i in ids:
            a[i >> 3] |= 1 << (i & 7)
        return int.from_bytes(a, "little")

    by_col = [to_bitset(ids) for ids in raw]
    avail_init = (1 << len(rows_all)) - 1
    live_init = set(range(n + k))
    nodes = 0
    picked = []
    sol = None
    capped = False

    def popcount(x):
        return bin(x).count("1")

    def dfs(avail, live):
        nonlocal nodes, sol, capped
        nodes += 1
        if nodes > node_limit:
            capped = True
            return False
        if not live:
            sol = [None] * k
            for r_idx in picked:
                m, cols = rows_all[r_idx]
                c_id = cols[-1] - n
                sol[c_id] = list(points_of(m))
            return True
        best_mask = -1
        small = len(rows_all) + 1
        for col in live:
            ok = by_col[col] & avail
            if not ok:
                return False
            cnt = popcount(ok)
            if cnt < small:
                small = cnt
                best_mask = ok
                if small == 1:
                    break
        cur = best_mask
        while cur:
            b = cur & -cur
            cur -= b
            r_idx = b.bit_length() - 1
            _, cols = rows_all[r_idx]
            bad = 0
            for col in cols:
                bad |= by_col[col]
            picked.append(r_idx)
            if dfs(avail & ~bad, live.difference(cols)):
                return True
            picked.pop()
            if capped:
                return False
        return False

    t0 = time.perf_counter()
    found = dfs(avail_init, live_init)
    return {
        "found": found,
        "capped": capped,
        "nodes": nodes,
        "total_rows": len(rows_all),
        "seconds": round(time.perf_counter() - t0, 4),
        "solution": sol,
    }


def morph_candidates_full(group, n=82, max_drop=2, min_sz=9, max_sz=11):
    """Drop <= max_drop marks from `group`, apply arbitrary rigid translation and/or reflection in [1..n],
    then re-insert any valid Sidon marks in [1..n] to reach size in [min_sz..max_sz].
    """
    cores = set()
    for drop in range(0, max_drop + 1):
        if len(group) - drop < 1:
            continue
        for sub in it.combinations(group, len(group) - drop):
            mn = min(sub)
            r0 = tuple(sorted(x - mn for x in sub))
            span = r0[-1]
            r1 = tuple(sorted(span - x for x in r0))
            for r in (r0, r1):
                for s in range(1, n - span + 1):
                    cores.add(mask_of(s + x for x in r))

    out = set()
    for cm in sorted(cores):
        cpts = points_of(cm)
        clen = len(cpts)
        if min_sz <= clen <= max_sz:
            out.add(cm)
        if clen >= max_sz:
            continue
        dmask = 0
        for i in range(clen):
            for j in range(i):
                dmask |= 1 << (cpts[i] - cpts[j])
        allowed = [x for x in range(1, n + 1) if not ((cm >> (x - 1)) & 1)]

        def ext(cur_m, cur_len, dm, cand):
            if min_sz <= cur_len <= max_sz:
                out.add(cur_m)
            if cur_len == max_sz or cur_len + len(cand) < min_sz:
                return
            pts = points_of(cur_m)
            nxt = []
            for x in cand:
                add = 0
                ok = True
                for y in pts:
                    b = 1 << abs(x - y)
                    if b & (dm | add):
                        ok = False
                        break
                    add |= b
                if ok:
                    nxt.append((x, add))
            for idx_n, (x, add) in enumerate(nxt):
                if cur_len + 1 + (len(nxt) - 1 - idx_n) < min_sz:
                    break
                ext(cur_m | (1 << (x - 1)), cur_len + 1, dm | add, [v for v, _ in nxt[idx_n + 1 :]])

        ext(cm, clen, dmask, allowed)
    return sorted(out)


def pooled_genetic_exact_cover(reps, xiu80, n=82, max_drop=1, min_sz=9, max_sz=11, node_limit=5_000_000):
    """Pool ALL classes across all 5 [81]-representatives and xiu80 (cross-partition recombination),
    allowing every class to drop <= max_drop marks, translate/reflect anywhere in [1..n],
    and re-insert marks up to [min_sz..max_sz]. Then test if ANY 8 disjoint members of the
    unified pool partition [1..n]!
    """
    t0 = time.perf_counter()
    pool = set()
    all_groups = [g for rep in reps for g in rep["parts"]] + list(xiu80)
    for g in all_groups:
        for m in morph_candidates_full(g, n=n, max_drop=max_drop, min_sz=min_sz, max_sz=max_sz):
            pool.add(m)
    rows_all = sorted(pool)
    gen_s = round(time.perf_counter() - t0, 3)

    # Exact cover of [1..n] using EXACTLY 8 disjoint sets from rows_all!
    raw = [[] for _ in range(n)]
    cols_of = []
    for i, m in enumerate(rows_all):
        pts = tuple(x - 1 for x in points_of(m))
        cols_of.append(pts)
        for p in pts:
            raw[p].append(i)
    width = (len(rows_all) + 7) // 8

    def to_bitset(ids):
        a = bytearray(width)
        for i in ids:
            a[i >> 3] |= 1 << (i & 7)
        return int.from_bytes(a, "little")

    by_col = [to_bitset(ids) for ids in raw]
    avail_init = (1 << len(rows_all)) - 1
    live_init = set(range(n))
    nodes = 0
    picked = []
    sol = None
    capped = False

    def dfs(avail, live, left_k):
        nonlocal nodes, sol, capped
        nodes += 1
        if nodes > node_limit:
            capped = True
            return False
        if not live:
            if left_k == 0:
                sol = [list(points_of(rows_all[r_i])) for r_i in picked]
                return True
            return False
        if left_k == 0 or len(live) > 11 * left_k or len(live) < min_sz * left_k:
            return False
        best_mask = -1
        small = len(rows_all) + 1
        for col in live:
            ok = by_col[col] & avail
            if not ok:
                return False
            cnt = bin(ok).count("1")
            if cnt < small:
                small = cnt
                best_mask = ok
                if small == 1:
                    break
        cur = best_mask
        while cur:
            b = cur & -cur
            cur -= b
            r_i = b.bit_length() - 1
            pts = cols_of[r_i]
            bad = 0
            for p in pts:
                bad |= by_col[p]
            picked.append(r_i)
            if dfs(avail & ~bad, live.difference(pts), left_k - 1):
                return True
            picked.pop()
            if capped:
                return False
        return False

    t1 = time.perf_counter()
    found = dfs(avail_init, live_init, 8)
    return {
        "found": found,
        "capped": capped,
        "pool_rows": len(rows_all),
        "gen_s": gen_s,
        "nodes": nodes,
        "cover_s": round(time.perf_counter() - t1, 4),
        "solution": sol,
    }


def main():
    reps = json.loads((ROOT / "r3" / "recover81" / "representatives81.json").read_text(encoding="utf-8"))
    xiu80 = json.loads((ROOT / "r2" / "overlap" / "xiu80.json").read_text(encoding="utf-8"))

    print("=== Phase 4: Cross-partition genetic ruler recombination across ALL 5 [81]-reps + xiu80 ===")
    res_pool0 = pooled_genetic_exact_cover(reps, xiu80, n=82, max_drop=0, min_sz=9, max_sz=11, node_limit=5_000_000)
    print("Pooled drop<=0 (sizes 9..11):", {k: v for k, v in res_pool0.items() if k != "solution"})
    if res_pool0["found"]:
        assert check(res_pool0["solution"], 82)["valid"]
        print("VALID [82] WITNESS!", res_pool0["solution"])
        return

    res_pool1_t2 = pooled_genetic_exact_cover(reps, xiu80, n=82, max_drop=1, min_sz=10, max_sz=11, node_limit=2_000_000)
    print("Pooled drop<=1 (sizes 10..11, targets 11^2 10^6):", {k: v for k, v in res_pool1_t2.items() if k != "solution"})
    if res_pool1_t2["found"]:
        assert check(res_pool1_t2["solution"], 82)["valid"]
        print("VALID [82] WITNESS!", res_pool1_t2["solution"])
        return


    print("=== Phase 1: Exact rigid per-class translation/reflection + <=1 point insertion (max_drop=0) ===")
    for idx, rep in enumerate(reps):
        cid = rep["case"][0]
        rows = [morph_candidates_full(g, 82, max_drop=0, min_sz=9, max_sz=11) for g in rep["parts"]]
        res = exact_cover_by_class(82, rows, node_limit=5_000_000)
        print(f"rep[{idx}] case={cid} (drop<=0, 9..11): per_class={[len(r) for r in rows]} -> {res}")
        if res["found"]:
            assert check(res["solution"], 82)["valid"]
            print("VALID [82] WITNESS!", res["solution"])
            return

    rows_xiu0 = [morph_candidates_full(g, 82, max_drop=0, min_sz=10, max_sz=11) for g in xiu80]
    res_xiu0 = exact_cover_by_class(82, rows_xiu0, node_limit=5_000_000)
    print(f"xiu80 (drop<=0, 10..11): per_class={[len(r) for r in rows_xiu0]} -> {res_xiu0}")

    print("\n=== Phase 2: Rigid translate/reflect after dropping <=1 mark + full re-insertion (max_drop=1, sizes 9..11) ===")
    for idx, rep in enumerate(reps):
        cid = rep["case"][0]
        t0 = time.perf_counter()
        rows1 = [morph_candidates_full(g, 82, max_drop=1, min_sz=9, max_sz=11) for g in rep["parts"]]
        gen_s = round(time.perf_counter() - t0, 3)
        res1 = exact_cover_by_class(82, rows1, node_limit=5_000_000)
        print(f"rep[{idx}] case={cid} (drop<=1, 9..11): total_rows={res1['total_rows']} gen_s={gen_s} found={res1['found']} capped={res1['capped']} nodes={res1['nodes']} cover_s={res1['seconds']}")
        if res1["found"]:
            assert check(res1["solution"], 82)["valid"]
            print("VALID [82] WITNESS!", res1["solution"])
            return

    rows_xiu1 = [morph_candidates_full(g, 82, max_drop=1, min_sz=10, max_sz=11) for g in xiu80]
    res_xiu1 = exact_cover_by_class(82, rows_xiu1, node_limit=5_000_000)
    print(f"xiu80 (drop<=1, 10..11): total_rows={res_xiu1['total_rows']} found={res_xiu1['found']} capped={res_xiu1['capped']} nodes={res_xiu1['nodes']} cover_s={res_xiu1['seconds']}")

    print("\n=== Phase 3: Rigid translate/reflect after dropping <=2 marks + full re-insertion for 11^2 10^6 (max_drop=2, sizes 10..11) ===")
    for idx, rep in enumerate(reps):
        cid = rep["case"][0]
        t0 = time.perf_counter()
        rows2 = [morph_candidates_full(g, 82, max_drop=2, min_sz=10, max_sz=11) for g in rep["parts"]]
        gen_s = round(time.perf_counter() - t0, 3)
        res2 = exact_cover_by_class(82, rows2, node_limit=5_000_000)
        print(f"rep[{idx}] case={cid} (drop<=2, 11^2 10^6): total_rows={res2['total_rows']} gen_s={gen_s} found={res2['found']} capped={res2['capped']} nodes={res2['nodes']} cover_s={res2['seconds']}")
        if res2["found"]:
            assert check(res2["solution"], 82)["valid"]
            print("VALID [82] WITNESS!", res2["solution"])
            return

    t0 = time.perf_counter()
    rows_xiu2 = [morph_candidates_full(g, 82, max_drop=2, min_sz=10, max_sz=11) for g in xiu80]
    gen_s = round(time.perf_counter() - t0, 3)
    res_xiu2 = exact_cover_by_class(82, rows_xiu2, node_limit=5_000_000)
    print(f"xiu80 (drop<=2, 11^2 10^6): total_rows={res_xiu2['total_rows']} gen_s={gen_s} found={res_xiu2['found']} capped={res_xiu2['capped']} nodes={res_xiu2['nodes']} cover_s={res_xiu2['seconds']}")


if __name__ == "__main__":
    main()
