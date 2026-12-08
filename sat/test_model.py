"""Small exhaustive independent semantics and stored proof regression (stdlib only)."""
from itertools import combinations_with_replacement, product
from pathlib import Path
import tempfile
import unittest

from check_proof import check
from encode import clauses, header, line, shape


HERE = Path(__file__).resolve().parent


class Encoding(unittest.TestCase):
    def test_exactly_sidon(self):
        # Direct check for every k-coloring compares numeric pair sums, not buckets.
        for k, nmax in [(1,5),(2,8),(3,5)]:
            for n in range(1, nmax+1):
                raw = list(clauses(n,k)); nv, nc, _ = shape(n,k)
                self.assertEqual(len(raw), nc)
                sat_count = 0
                for coloring in product(range(k), repeat=n):
                    part = [[i+1 for i, c in enumerate(coloring) if c==target] for target in range(k)]
                    sums = [[a+b for a,b in combinations_with_replacement(g, 2)] for g in part]
                    by_definition = all(part) and all(len(s) == len(set(s)) for s in sums)
                    # Decode each DIMACS variable directly, independent of var().
                    assignment = {i*k+c+1 for i,c in enumerate(coloring)}
                    by_cnf = all(any((abs(x) in assignment) == (x>0) for x in cl) for cl in raw)
                    self.assertEqual(by_cnf, by_definition, (n,k,coloring))
                    sat_count += by_cnf
                if k==2 and n in (7,8):
                    self.assertEqual(sat_count>0, n==7)
                self.assertEqual(nv,n*k)

    def test_non_onehot(self):
        # Consider arbitrary truth values, not only well-formed point colorings.
        n,k=3,2
        cls=list(clauses(n,k))
        for bits in product([False,True], repeat=n*k):
            if all(sum(bits[i*k:(i+1)*k])==1 for i in range(n)):
                continue
            self.assertFalse(all(any(bits[abs(x)-1]==(x>0) for x in cl) for cl in cls))

    def test_saved_proof(self):
        cnf = HERE/'results/n8/input.cnf'; proof=HERE/'results/n8/proof.drat'
        self.assertEqual(cnf.read_bytes(), header(8,2)+b''.join(line(c) for c in clauses(8,2)))
        self.assertEqual(check(cnf,proof), {'rup':21,'rat':0,'deletions':2})
        with tempfile.TemporaryDirectory() as tmp:
            wrong = Path(tmp)/'bogus.drat'
            wrong.write_text('0\n', encoding='ascii')
            with self.assertRaises(ValueError):
                check(cnf, wrong)


if __name__ == '__main__':
    unittest.main(verbosity=2)
