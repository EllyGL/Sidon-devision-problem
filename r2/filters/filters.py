"""Exact, solver-free necessary conditions and certificate verifiers for [82] 8-color Sidon profiles.

Covers:
1. Endpoint family classification for t=2 ([11^2 10^6]) and t=3 ([11^3 10^4 9]),
   conditional on Roldan-Pensado, Raggi, Garibay (arXiv:2611.41715, Section 5.5).
2. Uniform-family equivalence proof & verifier: for |S|=r uniform families (r=10),
   signed weights with threshold z (Lemma 4.2(b) of arXiv:2611.41715) reduce algebraically
   to nonnegative packing weights (Lemma 4.2(a)) with target t_need = (|U| - f) / r.
3. Exact integer packing weight certificate verifier and multiplicative-weights (MWU)
   certificate generator for S_10(U) (fast solver-free filter for t=3 complements U).
4. Sidon-conflict-enhanced dual certificate verifier (incorporating 3-AP and 4-sum
   forbidden tuples on the leftover 9-class C_9).
"""
from __future__ import annotations
import math
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

G_RULER: Tuple[int, ...] = (0, 0, 1, 3, 6, 11, 17, 25, 34, 44, 55, 72, 85)


def is_sidon(pts: Sequence[int]) -> bool:
    """Return True iff pts has all pairwise sums a+b (a<=b) distinct."""
    arr = sorted(pts)
    if len(arr) != len(set(arr)):
        return False
    sums: Set[int] = set()
    for i, a in enumerate(arr):
        for j in range(i + 1):
            s = a + arr[j]
            if s in sums:
                return False
            sums.add(s)
    return True


def classify_large_tuple(
    n: int,
    profile: Sequence[int],
    large_sets: Sequence[Sequence[int]],
) -> Dict[str, object]:
    """Classify a disjoint t-tuple of 11-element Sidon sets on [n] (n=82) by endpoint coverage.

    Conditional on the exhaustive [81] classification for >=3 classes of size 11
    (Roldan-Pensado, Raggi, Garibay, arXiv:2611.41715, Section 5.5):
    - Profile [11,11,10,10,10,10,10,10] (t=2):
      Deleting 1 (and shifting by -1) or deleting 82 yields a valid [81] 8-partition.
      Its number of 11-classes cannot exceed 2. That gives no endpoint restriction on t=2:
      both 'both_endpoints_in_11' and 'missing_endpoint_in_11' remain open families.
    - Profile [11,11,11,10,10,10,10,9] (t=3):
      * Neither 1 nor 82 can lie in the 9-class (otherwise deleting that endpoint gives
        [11^3 10^4 8] on [81], excluded by Section 5.5).
      * If either 1 or 82 lies in a 10-class (so NOT both 1 and 82 are covered by the
        three 11-classes), deleting that endpoint leaves three 11-classes on [81], which
        MUST be one of the 5 exhaustive [81] representatives (up to reflection) of shape
        [11^3 10^3 9^2] extended at one endpoint into a 9-class.
      * In all other t=3 solutions, BOTH 1 and 82 lie in the union of the three 11-classes.
    """
    prof = tuple(sorted(profile, reverse=True))
    if sum(prof) != n or len(prof) != 8:
        raise ValueError("profile must have 8 sizes summing to n")
    union: Set[int] = set()
    for s in large_sets:
        if len(s) != 11 or not is_sidon(s):
            raise ValueError("each fixed large set must be an 11-element Sidon set")
        if any(x < 1 or x > n or x in union for x in s):
            raise ValueError("large sets must be pairwise disjoint subsets of [1..n]")
        union.update(s)

    has_left = 1 in union
    has_right = n in union
    both = has_left and has_right

    if prof == (11, 11, 11, 10, 10, 10, 10, 9):
        if len(large_sets) != 3:
            raise ValueError("t=3 profile expects 3 fixed 11-classes")
        family = "t3_interior_both_endpoints_in_11" if both else "t3_boundary_from_5_reps_81"
        prunable_outside_5_reps = not both
    elif prof == (11, 11, 10, 10, 10, 10, 10, 10):
        if len(large_sets) != 2:
            raise ValueError("t=2 profile expects 2 fixed 11-classes")
        family = "t2_both_endpoints_in_11" if both else "t2_endpoint_in_10_unrestricted"
        prunable_outside_5_reps = False
    else:
        raise ValueError(f"unsupported profile: {prof}")

    return {
        "profile": prof,
        "has_1": has_left,
        "has_n": has_right,
        "both_endpoints_in_11": both,
        "family": family,
        "reduces_to_five_81_representatives": prunable_outside_5_reps,
    }


def enumerate_sidon_k(points: Sequence[int], k: int) -> List[Tuple[int, ...]]:
    """Enumerate all k-element Sidon subsets of a sorted integer sequence `points`."""
    pts = sorted(set(points))
    n = len(pts)
    if k == 0:
        return [()]
    if n < k:
        return []
    max_p = pts[-1]
    out: List[Tuple[int, ...]] = []
    cur = [0] * k

    def rec(j: int, start: int, dmask: int) -> None:
        if j == k:
            out.append(tuple(cur))
            return
        r = k - j
        limit_g = G_RULER[r] if r < len(G_RULER) else r * (r - 1) // 2
        for i in range(start, n - r + 1):
            x = pts[i]
            if x + limit_g > max_p:
                break
            nd = dmask
            ok = True
            for t in range(j):
                bit = 1 << (x - cur[t])
                if nd & bit:
                    ok = False
                    break
                nd |= bit
            if ok:
                cur[j] = x
                rec(j + 1, i + 1, nd)

    rec(0, 0, 0)
    return out


def check_cut_order_bounds(points: Sequence[int], remaining_sizes: Sequence[int]) -> Tuple[bool, Optional[int]]:
    """Necessary condition on U from optimal Golomb spans across every order cut U_L | U_R.

    Returns (True, None) if every cut admits feasible per-class splits, else (False, cut_index).
    """
    pts = sorted(set(points))
    n_u = len(pts)
    if n_u != sum(remaining_sizes):
        return False, -1
    if n_u == 0:
        return True, None
    u_min, u_max = pts[0], pts[-1]
    for idx in range(n_u + 1):
        l_span = (pts[idx - 1] - u_min) if idx > 0 else -1
        r_span = (u_max - pts[idx]) if idx < n_u else -1
        min_l = 0
        max_l = 0
        for k in remaining_sizes:
            lo_a = k + 1
            hi_a = -1
            for a in range(k + 1):
                b = k - a
                if (a == 0 or G_RULER[a] <= l_span) and (b == 0 or G_RULER[b] <= r_span):
                    if a < lo_a:
                        lo_a = a
                    if a > hi_a:
                        hi_a = a
            if lo_a > hi_a:
                return False, idx
            min_l += lo_a
            max_l += hi_a
        if not (min_l <= idx <= max_l):
            return False, idx
    return True, None


def verify_packing_weight_certificate(
    u_points: Sequence[int],
    family: Sequence[Sequence[int]],
    weights: Dict[int, int],
    min_disjoint_needed: int,
    threshold_L: int,
) -> Dict[str, object]:
    """Verify an exact integer packing weight certificate (Lemma 4.2(a)).

    Certifies that `family` does NOT contain `min_disjoint_needed` pairwise disjoint sets:
    - weights[x] >= 0 for all x in u_points
    - threshold_L > 0
    - sum_{x in S} weights[x] >= threshold_L for EVERY S in family
    - sum_{x in u_points} weights[x] < min_disjoint_needed * threshold_L
    """
    if threshold_L <= 0 or min_disjoint_needed <= 0:
        return {"valid": False, "reason": "nonpositive_L_or_target"}
    u_set = sorted(set(u_points))
    for x in u_set:
        if weights.get(x, -1) < 0 or not isinstance(weights.get(x), int):
            return {"valid": False, "reason": f"invalid_weight_at_{x}"}
    total_w = sum(weights[x] for x in u_set)
    if not family:
        return {
            "valid": True,
            "total_weight": total_w,
            "min_set_weight": None,
            "bound_rhs": min_disjoint_needed * threshold_L,
        }
    min_s = min(sum(weights[x] for x in s) for s in family)
    if min_s < threshold_L:
        return {
            "valid": False,
            "reason": "set_below_threshold",
            "total_weight": total_w,
            "min_set_weight": min_s,
            "threshold_L": threshold_L,
        }
    ok = total_w < min_disjoint_needed * threshold_L
    return {
        "valid": ok,
        "reason": None if ok else "total_weight_not_below_target",
        "total_weight": total_w,
        "min_set_weight": min_s,
        "threshold_L": threshold_L,
        "bound_rhs": min_disjoint_needed * threshold_L,
    }


def signed_to_nonnegative_weights(
    u_points: Sequence[int],
    r_uniform_size: int,
    leftover_f: int,
    signed_weights: Dict[int, int],
    threshold_z: int,
) -> Tuple[Dict[int, int], int]:
    """Convert any uniform-family signed-weight certificate (w, z) (Lemma 4.2(b))
    into an equivalent nonnegative packing certificate (d, L) (Lemma 4.2(a)).

    Algebraic equivalence when every S in F has size r and |U| - f = t_need * r > 0:
    Suppose w(S) >= 0 for all S in F and sum_{x in U} w(x) < f*z - sum_{x in U} max(0, z - w(x)).
    Since w(x) + max(0, z - w(x)) = max(z, w(x)) = z + max(0, w(x) - z), this inequality is:
        (|U| - f) * z + sum_{x in U} max(0, w(x) - z) < 0,
    which forces z < 0. Setting L = -r * z > 0 and d(x) = max(0, w(x) - z) >= 0 gives:
    - For every S in F (|S|=r): sum_{x in S} d(x) >= sum_{x in S} (w(x) - z) = w(S) + L >= L.
    - Total weight: sum_{x in U} d(x) < -(|U| - f) * z = ((|U| - f) / r) * L = t_need * L.
    """
    if threshold_z >= 0:
        raise ValueError("valid signed certificate with |U| > f requires threshold_z < 0")
    L = -r_uniform_size * threshold_z
    d = {x: max(0, signed_weights[x] - threshold_z) for x in u_points}
    return d, L


def enumerate_sidon_conflict_tuples(u_points: Sequence[int]) -> List[Tuple[int, ...]]:
    """List all minimal non-Sidon subsets of u_points:
    - 3-term arithmetic progressions (a, b, c) with a < b < c and a + c = 2*b
    - 4-element equal-sum tuples (a, b, c, d) with a < b < c < d and a + d = b + c
    """
    pts = sorted(set(u_points))
    u_set = set(pts)
    out: List[Tuple[int, ...]] = []
    n = len(pts)
    for i in range(n):
        a = pts[i]
        for k in range(i + 2, n):
            c = pts[k]
            s = a + c
            if (s & 1) == 0 and (s >> 1) in u_set:
                out.append((a, s >> 1, c))
    by_sum: Dict[int, List[Tuple[int, int]]] = {}
    for i in range(n):
        a = pts[i]
        for j in range(i + 1, n):
            b = pts[j]
            s = a + b
            prev = by_sum.get(s)
            if prev is not None:
                for p0, p1 in prev:
                    out.append((p0, a, b, p1))
                prev.append((a, b))
            else:
                by_sum[s] = [(a, b)]
    return out


def verify_conflict_dual_certificate(
    u_points: Sequence[int],
    family: Sequence[Sequence[int]],
    point_u: Dict[int, int],
    conflict_lambdas: Sequence[Tuple[Sequence[int], int]],
    min_disjoint_needed: int,
    threshold_L: int,
) -> Dict[str, object]:
    """Verify a Sidon-conflict-enhanced integer dual certificate on U.

    Theorem (Conflict-Enhanced Dual Certificate for [11^3 10^4 9]):
    Suppose U is partitioned into `t` (t=4) disjoint sets S_1,...,S_t from `family`
    PLUS one leftover Sidon set C_9 = U \\ (S_1 U ... U S_t).
    Let u: U -> Z_{>=0} and let {(T_j, lam_j)} be minimal non-Sidon conflict tuples T_j subset U
    with integer weights lam_j >= 0. Define effective signed point weights:
        w(x) = u(x) - sum_{j : x in T_j} lam_j.
    If for every S in `family`, sum_{x in S} w(x) >= L (L > 0), then for X = S_1 U ... U S_t:
        t * L <= sum_{i=1}^t w(S_i) = sum_{x in X} u(x) - sum_j lam_j * |T_j cap X|.
    Because C_9 = U \\ X is Sidon, NO non-Sidon tuple T_j can lie inside C_9, so |T_j cap X| >= 1
    for every j! Since u(x) >= 0 and lam_j >= 0, we obtain:
        t * L <= sum_{x in U} u(x) - sum_j lam_j.
    Therefore, if sum_{x in U} u(x) - sum_j lam_j < t * L, NO such completion exists.
    """
    if threshold_L <= 0 or min_disjoint_needed <= 0:
        return {"valid": False, "reason": "nonpositive_L_or_target"}
    u_set = set(u_points)
    for x in u_set:
        val = point_u.get(x, -1)
        if not isinstance(val, int) or val < 0:
            return {"valid": False, "reason": f"invalid_u_at_{x}"}

    eff_w = {x: point_u[x] for x in u_set}
    sum_lam = 0
    for tup, lam in conflict_lambdas:
        if not isinstance(lam, int) or lam < 0:
            return {"valid": False, "reason": "negative_or_nonint_lambda"}
        t_pts = tuple(tup)
        if len(t_pts) != len(set(t_pts)) or any(x not in u_set for x in t_pts):
            return {"valid": False, "reason": "conflict_tuple_outside_U"}
        if is_sidon(t_pts):
            return {"valid": False, "reason": f"tuple_is_sidon_{t_pts}"}
        sum_lam += lam
        for x in t_pts:
            eff_w[x] -= lam

    obj_lhs = sum(point_u[x] for x in u_set) - sum_lam
    if not family:
        return {"valid": obj_lhs < min_disjoint_needed * threshold_L, "objective": obj_lhs, "min_set_weight": None}

    min_s = min(sum(eff_w[x] for x in s) for s in family)
    if min_s < threshold_L:
        return {
            "valid": False,
            "reason": "set_below_threshold",
            "objective": obj_lhs,
            "min_set_weight": min_s,
            "threshold_L": threshold_L,
        }
    ok = obj_lhs < min_disjoint_needed * threshold_L
    return {
        "valid": ok,
        "reason": None if ok else "objective_not_below_target",
        "objective": obj_lhs,
        "min_set_weight": min_s,
        "threshold_L": threshold_L,
        "bound_rhs": min_disjoint_needed * threshold_L,
    }


def find_mwu_packing_certificate(
    u_points: Sequence[int],
    family: Sequence[Sequence[int]],
    min_disjoint_needed: int,
    iterations: int = 400,
    scale_L: int = 100000,
) -> Optional[Tuple[Dict[int, int], int]]:
    """Fast solver-free Multiplicative Weights Update (MWU) generator for integer certificates.

    Returns (weights_dict, verified_min_set_weight) if it proves tau*(family) < min_disjoint_needed,
    else None.
    """
    u_list = sorted(set(u_points))
    if len(family) < min_disjoint_needed:
        return ({x: 0 for x in u_list}, scale_L) if not family else None
    load = {x: 0.0 for x in u_list}
    best_ratio = float("inf")
    best_wx: Optional[Dict[int, float]] = None

    for it in range(1, iterations + 1):
        eta = 0.05 if it <= iterations // 3 else (0.12 if it <= 2 * iterations // 3 else 0.25)
        wx = {x: math.exp(eta * load[x]) for x in u_list}
        sum_w = sum(wx.values())
        min_s = float("inf")
        best_s: Optional[Sequence[int]] = None
        for s in family:
            ws = sum(wx[x] for x in s)
            if ws < min_s:
                min_s = ws
                best_s = s
        ratio = sum_w / min_s
        if ratio < best_ratio:
            best_ratio = ratio
            best_wx = {x: wx[x] / min_s for x in u_list}
            if best_ratio < min_disjoint_needed - 1e-3:
                int_w = {x: int(math.ceil(best_wx[x] * scale_L)) for x in u_list}
                min_int_s = min(sum(int_w[x] for x in s) for s in family)
                ver = verify_packing_weight_certificate(u_list, family, int_w, min_disjoint_needed, min_int_s)
                if ver["valid"]:
                    return int_w, min_int_s
        assert best_s is not None
        for x in best_s:
            load[x] += 1.0

    if best_wx is not None and best_ratio < min_disjoint_needed:
        int_w = {x: int(math.ceil(best_wx[x] * scale_L)) for x in u_list}
        min_int_s = min(sum(int_w[x] for x in s) for s in family)
        ver = verify_packing_weight_certificate(u_list, family, int_w, min_disjoint_needed, min_int_s)
        if ver["valid"]:
            return int_w, min_int_s
    return None
