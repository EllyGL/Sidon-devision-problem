import itertools as it, time, unittest
from overlap import mask,rows,solve


def ok(g):
    s=[a+b for a,b in it.combinations_with_replacement(g,2)]; return len(s)==len(set(s))

class Tests(unittest.TestCase):
    def test_all_rows(self):
        g=[1,2,5];n=9
        for r in range(4):
            self.assertEqual(rows(n,g,r,2,4),sorted(mask(s) for k in range(2,5) for s in it.combinations(range(1,n+1),k) if ok(s) and len(set(g)-set(s))<=r))

    def test_search(self):
        gs=[[1,2,5],[3,4,6]]
        for n in (7,8):
            for r in range(4):
                qq=[rows(n,g,r,2,4) for g in gs]
                for t in ([[3,4],[2,5]] if n==7 else [[4,4]]):
                    ans=solve(n,qq,[t],10000,time.perf_counter()+10)
                    brute=any(not a&b and (a|b).bit_count()==n and sorted((a.bit_count(),b.bit_count()))==sorted(t) for a in qq[0] for b in qq[1]);self.assertEqual(ans['solution'] is not None,brute)
                    self.assertTrue(all(v['status']!='budget' for v in ans['detail'].values()))

if __name__=='__main__':unittest.main(verbosity=2)
