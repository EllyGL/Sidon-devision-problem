"""Compare local proof search with brute force on tiny balls, and reject corrupt traces."""
import gzip, itertools, json, tempfile, time, unittest
from pathlib import Path
from search import attempt
from check import check


def sidon(g):
    diffs=[b-a for a,b in itertools.combinations(sorted(g),2)]
    return len(set(diffs))==len(diffs)


def brute(groups, radius):
    old={v:c for c,g in enumerate(groups) for v in g}; n=len(old)+1; k=len(groups)
    for tup in itertools.product(range(k),repeat=n):
        if sum(tup[x-1]!=old[x] for x in old)>radius or len(set(tup))!=k: continue
        if all(sidon([i for i,c in enumerate(tup,1) if c==j]) for j in range(k)): return True
    return False


class BallTests(unittest.TestCase):
    def test_small_vs_enumeration(self):
        with tempfile.TemporaryDirectory() as td:
            s=Path(td)/'seed.json'; f=Path(td)/'proof.gz'; hits=set()
            for m in (5,6,7):
                for left in itertools.combinations(range(1,m+1),3):
                    gs=[left,sorted(set(range(1,m+1))-set(left))]
                    if not all(map(sidon,gs)): continue
                    s.write_text(json.dumps(gs))
                    for r in range(min(3,len(gs[1]))):
                        st,n,data=attempt(gs,r,f,time.perf_counter()+5,10000)
                        self.assertEqual(st,'candidate' if brute(gs,r) else 'covered')
                        hits.add(st)
                        if st=='covered': self.assertEqual(check(s,r,f)['tree_nodes'],n)
                        else:
                            self.assertTrue(all(map(sidon,data)))
                            self.assertEqual(sorted(sum(data,[])),list(range(1,m+2)))
                            self.assertLessEqual(sum(x not in data[c] for c,g in enumerate(gs) for x in g),r)
            self.assertEqual(hits,{'candidate','covered'})

    def test_rejects_corruption(self):
        s=Path(__file__).resolve().parents[1]/'sources/paper81.json'
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'proof.gz'; gs=json.loads(s.read_text()); st,_,_=attempt(gs,0,f,time.perf_counter()+5,100); self.assertEqual(st,'covered')
            data=gzip.decompress(f.read_bytes()); self.assertTrue(check(s,0,f)['checked'])
            for damaged in [data[:-5],data[:7]+bytes(4)+data[11:],data+b'!',data[:5]+b'\x01'+data[6:]]:
                f.write_bytes(gzip.compress(damaged));
                with self.assertRaises(ValueError): check(s,0,f)


if __name__=='__main__': unittest.main(verbosity=2)
