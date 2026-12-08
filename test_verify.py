import itertools
import json
import unittest
from pathlib import Path
from verify import check

ROOT = Path(__file__).resolve().parent


class VerifyTests(unittest.TestCase):
    def test_paper81(self):
        groups = json.loads((ROOT / 'sources/paper81.json').read_text(encoding='utf-8-sig'))
        r = check(groups, 81)
        self.assertTrue(r['valid'], r)
        self.assertEqual(sum(r['sizes']), 81)
        self.assertEqual(r['pair_counts'], [len(g)*(len(g)+1)//2 for g in groups])

    def test_progression(self):
        r = check([[1, 2, 3]], 3, 1)
        self.assertFalse(r['valid'])
        self.assertEqual(r['collisions'], [{'group': 1, 'sum': 4, 'pairs': [[1, 3], [2, 2]]}])

    def test_four_distinct(self):
        r = check([[1, 2, 4, 5], [3]], 5, 2)
        self.assertEqual(r['collisions'], [{'group': 1, 'sum': 6, 'pairs': [[1, 5], [2, 4]]}])

    def test_missing_duplicate(self):
        r = check([[1], [2], [3], [4], [5], [6], [7], [7]], 8)
        self.assertFalse(r['valid'])
        self.assertEqual(r['issues'], [{'kind':'missing','values':[8]},
                         {'kind':'duplicate','value':7,'positions':[[7,1],[8,1]]}])
        self.assertFalse(check([[1, 1]], 1, 1)['valid'])

    def test_empty_wrong_group_count(self):
        r = check([[1], []], 1)
        self.assertEqual({i['kind'] for i in r['issues']}, {'group_count','empty_group'})

    def test_domain_and_types(self):
        r = check([[True, 0, 1.0, 2]], 1, 1)
        self.assertEqual({i['kind'] for i in r['issues']}, {'missing','not_integer','out_of_range'})
        self.assertFalse(check({'groups': [[1]]}, 1, 1)['valid'])
        self.assertFalse(check([None], 1, 1)['valid'])

    def test_difference_characterization(self):
        # Independent check: positive differences are distinct iff unordered sums incl. doubles are distinct.
        for bits in range(1 << 9):
            g = [i+1 for i in range(9) if bits & (1 << i)]
            d = [b-a for a,b in itertools.combinations(g, 2)]
            self.assertEqual(not check([g], 9, 1)['collisions'], len(set(d)) == len(d))


if __name__ == '__main__':
    unittest.main(verbosity=2)
