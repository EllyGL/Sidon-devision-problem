"""Regression for completed, zero-tail, changed, and truncated ledger rows."""
import tempfile
import unittest
from pathlib import Path

from audit import audit


HEADER = '# threecheck-v1 source=manifest first=0 stop=6769011 step=1 endpoint=0\n'
FIELDS = 'ordinal\ti\tj\tk\tstatus\troot_tens\tcandidate_tails\tvalid_tails\n'
RUN = '0\t1\t2\t3\texhausted\t20\t0\t0\n1\t4\t5\t6\texhausted\t300\t5\t0\n'
SUMMARY = '# COMPLETE done=2 stop=2 root_tens=320 candidate_tails=5 valid_tails=0\n'
PRIMARY = '# three-v1 endpoint=0 shard=0/1 mode=fixture\n'


class TestAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.tmp.cleanup)
        folder = Path(self.tmp.name)
        self.checker, self.primary = folder / 'checker.tsv', folder / 'primary.tsv'
        self.checker.write_text(HEADER + FIELDS + RUN + SUMMARY, encoding='ascii')
        self.primary.write_text(PRIMARY + FIELDS + RUN + '# COMPLETE done=2\n', encoding='ascii')

    def test_matches(self):
        self.assertEqual(audit(self.checker, self.primary, None)[1], (2, 320, 5, 1))

    def test_changed_zero_tail_row(self):
        self.primary.write_text(PRIMARY + FIELDS + RUN.replace('20\t0', '20\t1') + '# COMPLETE done=2\n', encoding='ascii')
        with self.assertRaisesRegex(ValueError, 'primary differs at 0'):
            audit(self.checker, self.primary, None)

    def test_truncated(self):
        for partial in ('', SUMMARY[:-1]):
            self.checker.write_text(HEADER + FIELDS + RUN + partial, encoding='ascii')
            with self.assertRaises(ValueError):
                audit(self.checker, self.primary, None)

    def test_missing_ordinal(self):
        self.checker.write_text(HEADER + FIELDS + RUN.replace('\n1\t', '\n2\t') + SUMMARY, encoding='ascii')
        with self.assertRaisesRegex(ValueError, 'ordinal/triple mismatch'):
            audit(self.checker, None, None)


if __name__ == '__main__':
    unittest.main()
