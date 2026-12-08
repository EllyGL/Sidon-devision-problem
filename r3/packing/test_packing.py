"""Verification tests for sidon82/r3/packing deliverables."""
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import rigid_morph as rm  # noqa: E402


class TestPacking(unittest.TestCase):
    def test_rigid_morph_positive_control_on_81(self):
        # Verify exact_cover_by_class recovers paper81 on [81] when given its 8 rigid classes!
        import json
        p81 = json.loads((ROOT / "sources" / "paper81.json").read_text(encoding="utf-8-sig"))
        rows = [rm.morph_candidates_full(g, n=81, max_drop=0, min_sz=9, max_sz=11) for g in p81]
        res = rm.exact_cover_by_class(81, rows, node_limit=100_000)
        self.assertTrue(res["found"])
        self.assertFalse(res["capped"])
        flat = sorted(x for grp in res["solution"] for x in grp)
        self.assertEqual(flat, list(range(1, 82)))
        for grp in res["solution"]:
            self.assertTrue(rm.is_sidon_tuple(grp))

    def test_packing_exe_selftest_and_sample2_log(self):
        exe = HERE / "Packing.exe"
        self.assertTrue(exe.exists(), "Packing.exe must exist")
        proc = subprocess.run([str(exe), "--selftest"], capture_output=True, text=True, check=True)
        self.assertIn("selftest=PASS", proc.stdout)
        self.assertIn("syn60_status=witness", proc.stdout)

        tsv = HERE / "sample2-results.tsv"
        self.assertTrue(tsv.exists(), "sample2-results.tsv must exist")
        lines = [ln for ln in tsv.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(lines), 9)  # header + 8 sample2 cases
        for ln in lines[1:]:
            cols = ln.split("\t")
            self.assertEqual(cols[1], "exhausted", f"Expected exhausted on {cols[0]}, got {cols[1]}")


if __name__ == "__main__":
    unittest.main()
