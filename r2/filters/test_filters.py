"""Unit tests for sidon82/r2/filters/filters.py (pure Python standard library)."""
import json
from pathlib import Path
import struct
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import filters  # noqa: E402


class TestFilters(unittest.TestCase):
    def test_endpoint_family_classification(self):
        p81 = json.loads((ROOT / "sources" / "paper81.json").read_text(encoding="utf-8-sig"))
        big81 = [g for g in p81 if len(g) == 11]
        # In paper81, big81 covers 1 and 81, not 82 -> on [82] it misses right endpoint 82.
        c_missing = filters.classify_large_tuple(82, [11, 11, 11, 10, 10, 10, 10, 9], big81)
        self.assertFalse(c_missing["both_endpoints_in_11"])
        self.assertEqual(c_missing["family"], "t3_boundary_from_5_reps_81")
        self.assertTrue(c_missing["reduces_to_five_81_representatives"])

        # Real t=3 triple on [82] covering both 1 and 82 (from sample3.tsv row 1)
        t3_both = [
            [3, 5, 12, 28, 29, 41, 60, 63, 68, 74, 78],
            [1, 4, 6, 15, 30, 31, 38, 51, 69, 73, 79],
            [2, 7, 14, 20, 36, 40, 57, 71, 72, 80, 82],
        ]
        c_both = filters.classify_large_tuple(82, [11, 11, 11, 10, 10, 10, 10, 9], t3_both)
        self.assertTrue(c_both["both_endpoints_in_11"])
        self.assertEqual(c_both["family"], "t3_interior_both_endpoints_in_11")
        self.assertFalse(c_both["reduces_to_five_81_representatives"])

        # For t=2 ([11^2 10^6]), missing an endpoint in 11-classes is NOT prunable via [81] t>=3 classification.
        c_t2 = filters.classify_large_tuple(82, [11, 11, 10, 10, 10, 10, 10, 10], big81[:2])
        self.assertFalse(c_t2["both_endpoints_in_11"])
        self.assertFalse(c_t2["reduces_to_five_81_representatives"])

    def test_paper_example_8_and_signed_equivalence(self):
        # Example 4.3 & 4.4 of arXiv:2611.41715: [8] has no two disjoint 4-element Sidon sets.
        u8 = list(range(1, 9))
        s4 = filters.enumerate_sidon_k(u8, 4)
        self.assertEqual(len(s4), 10)

        w_nonneg = {1: 3, 2: 2, 3: 1, 4: 0, 5: 0, 6: 1, 7: 2, 8: 3}
        rep = filters.verify_packing_weight_certificate(u8, s4, w_nonneg, min_disjoint_needed=2, threshold_L=7)
        self.assertTrue(rep["valid"])
        self.assertEqual(rep["total_weight"], 12)
        self.assertEqual(rep["min_set_weight"], 7)

        # Signed weights 5, 1, -3, -7, -7, -3, 1, 5 with f=0 (take z = -7) -> converts back to nonneg packing!
        w_signed = {1: 5, 2: 1, 3: -3, 4: -7, 5: -7, 6: -3, 7: 1, 8: 5}
        d, L = filters.signed_to_nonnegative_weights(u8, r_uniform_size=4, leftover_f=0, signed_weights=w_signed, threshold_z=-7)
        rep_conv = filters.verify_packing_weight_certificate(u8, s4, d, min_disjoint_needed=2, threshold_L=L)
        self.assertTrue(rep_conv["valid"])

        # MWU automatically finds a valid integer certificate on [8]
        found = filters.find_mwu_packing_certificate(u8, s4, min_disjoint_needed=2, iterations=80, scale_L=1000)
        self.assertIsNotNone(found)
        w_mwu, min_s = found
        self.assertTrue(filters.verify_packing_weight_certificate(u8, s4, w_mwu, 2, min_s)["valid"])

    def test_conflict_dual_strictly_stronger_on_toy_leftover(self):
        # Construct a toy U of 7 points where we need 1 set of size 4 from F and a Sidon leftover C of size 3:
        # Let U = {1, 2, 3, 5, 6, 8, 9}.
        # Suppose F = {(5, 6, 8, 9)} (note {5,6,8,9} sums: 10,11,13,14,12,14 -> wait 5+9=6+8=14 not Sidon;
        # take Sidon S1 = (1, 2, 5, 7) and S2 = (4, 6, 8, 9)? Let's check (1, 4, 6, 7)? 1+7=8=4+4 no; (1, 2, 5, 7) is Sidon!)
        # Take U = {1, 2, 3, 4, 5, 7, 8} (7 points), need t=1 set from F of size 4, leaving 3-element Sidon leftover C_3!
        # Take F = [(4, 5, 7, 8)? 4+8=5+7 no; take S_a = (1, 4, 6, 8)? 1+1=2,5,7,9,8,10,12,14,16 -> Sidon!
        # Wait: if S_a = (1, 4, 6, 8) in U = {1, 2, 3, 4, 6, 8} (6 pts, C_2 always Sidon).
        # For 7 pts: U = {1, 2, 3, 4, 6, 8, 13}:
        # S1 = (1, 4, 6, 13) -> sums: 2,5,7,14, 8,10,17, 12,19, 26 (all distinct -> Sidon!)
        # Leftover of S1 is {2, 3, 8}? {2,3,8} is Sidon! Instead make leftover {2, 3, 4} (a 3-AP: 2+4=2*3)!
        # Let U = {1, 2, 3, 4, 7, 12, 18}:
        # S1 = (1, 7, 12, 18) -> diffs: 6,11,17, 5,11 (wait 12-1=11 and 18-7=11 -> not Sidon).
        # S1 = (1, 7, 11, 18) -> diffs: 6,10,17, 4,11, 7 (all distinct -> Sidon! Leftover is {2,3,4}, NOT Sidon!)
        # S2 = (4, 7, 11, 18) -> diffs: 3,7,14, 4,11, 7 (7 repeats). Take S2 = (4, 7, 12, 18) -> diffs: 3,8,14, 5,11, 6 (all distinct -> Sidon! Leftover is {1,2,3}, NOT Sidon!)
        u_toy = [1, 2, 3, 4, 7, 12, 19]
        s1 = (1, 7, 12, 19)  # diffs: 6,11,18, 5,12, 7 -> Sidon! Leftover {2,3,4} is 3-AP!
        s2 = (4, 7, 12, 19)  # diffs: 3,8,15, 5,12, 7 -> Sidon! Leftover {1,2,3} is 3-AP!
        self.assertTrue(filters.is_sidon(s1))
        self.assertTrue(filters.is_sidon(s2))
        fam = [s1, s2]
        # Pure packing cannot exclude t=1 (since |fam|=2 >= 1, tau* >= 1)!
        self.assertIsNone(filters.find_mwu_packing_certificate(u_toy, fam, min_disjoint_needed=1, iterations=50))

        # Conflict-enhanced dual certificate DOES exclude t=1 leaving a Sidon 3-set!
        # Conflicts T1=(1,2,3) with lam=10, T2=(2,3,4) with lam=10.
        # Put u(7)=10, u(12)=0, u(19)=0, u(1)=10, u(4)=10, u(2)=0, u(3)=0:
        # eff_w(1) = 10 - 10 = 0; eff_w(4) = 10 - 10 = 0; eff_w(7) = 10 -> w(s1)=10>=10, w(s2)=10>=10!
        # Objective = sum u - sum lam = (10 + 10 + 10) - (10 + 10) = 10 (wait: need < 10! Let's give u(2)=0, u(3)=0, u(1)=5, u(4)=5, u(7)=15, lam1=10, lam2=10:
        # eff_w(1)=5-10=-5, eff_w(4)=5-10=-5, eff_w(7)=15 -> w(s1)=-5+15=10>=10, w(s2)=-5+15=10>=10!
        # Objective = (5 + 5 + 15) - (10 + 10) = 25 - 20 = 5 < 1 * 10 = 10 !!)
        point_u = {1: 5, 2: 0, 3: 0, 4: 5, 7: 15, 12: 0, 19: 0}
        confs = [((1, 2, 3), 10), ((2, 3, 4), 10)]
        rep = filters.verify_conflict_dual_certificate(u_toy, fam, point_u, confs, min_disjoint_needed=1, threshold_L=10)
        self.assertTrue(rep["valid"], msg=str(rep))
        self.assertEqual(rep["objective"], 5)
        self.assertEqual(rep["min_set_weight"], 10)

        # Verify conflict detector Rejects a Sidon tuple masquerading as a conflict
        bad_rep = filters.verify_conflict_dual_certificate(
            u_toy, fam, point_u, [((1, 2, 4), 10)], min_disjoint_needed=1, threshold_L=10
        )
        self.assertFalse(bad_rep["valid"])

    def test_real_82_t3_certificate_if_catalog_present(self):
        r82 = ROOT / "r2" / "four" / "r82.bin"
        if not r82.exists():
            self.skipTest("r82.bin not present")
        data = r82.read_bytes()
        rows = [lo | (hi << 64) for lo, hi in struct.iter_unpack("<QI", data)]
        self.assertEqual(len(rows), 8214)
        # Find the first triple in our deterministic stride probe that MWU certifies UNSAT on [82]
        # Probe indices: i=0 (has 1), scan first few disjoint triples until MWU certifies one
        certified_one = False
        m = len(rows)
        checked = 0
        for i in range(0, m, 31):
            if not (rows[i] & 1):
                continue
            for j in range(0, m, 37):
                if not ((rows[j] >> 81) & 1) or (rows[i] & rows[j]):
                    continue
                ij = rows[i] | rows[j]
                for k in range(0, m, 19):
                    if not (ij & rows[k]):
                        triple_mask = ij | rows[k]
                        u_pts = [x for x in range(1, 83) if not ((triple_mask >> (x - 1)) & 1)]
                        self.assertEqual(len(u_pts), 49)
                        s10 = filters.enumerate_sidon_k(u_pts, 10)
                        cert = filters.find_mwu_packing_certificate(u_pts, s10, min_disjoint_needed=4, iterations=450)
                        checked += 1
                        if cert is not None:
                            w_int, min_s = cert
                            ver = filters.verify_packing_weight_certificate(u_pts, s10, w_int, 4, min_s)
                            self.assertTrue(ver["valid"])
                            certified_one = True
                            break
                if certified_one or checked >= 12:
                    break
            if certified_one or checked >= 12:
                break
        self.assertTrue(certified_one, "Expected at least one real [82] t=3 triple certified UNSAT by integer weights within first 12 samples")


if __name__ == "__main__":
    unittest.main()
