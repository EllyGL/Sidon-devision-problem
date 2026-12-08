"""Exercises output-completion audit on tiny immutable derived fixtures."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import audit


class Journal(unittest.TestCase):
    def test_shard_coverage_fail_closed(self):
        here=Path(__file__).resolve().parent
        lines=(here/'wide3-local.tsv').read_text().splitlines()
        def check(files):
            with patch.object(sys,'argv',['audit','--total','192',*map(str,files)]),contextlib.redirect_stdout(io.StringIO()):
                audit.main()
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); paths=[]
            for i in range(4):
                p=d/f'shard{i}.tsv';paths.append(p)
                p.write_text('\n'.join([lines[0].replace('0/1',f'{i}/4'),lines[1],*lines[2:-1][i::4], '# COMPLETE seen=192 done=48 raw=0 elapsed_s=1'])+'\n')
            check(paths)
            for bad in [paths[:-1],paths[:-1]+[paths[0]]]:
                with self.assertRaises(ValueError):check(bad)
            p=paths[-1];initial=p.read_text();incomplete=initial.rsplit('#',1)[0]
            p.write_text(incomplete)
            with self.assertRaises(ValueError):check(paths)
            p.write_text(initial.replace('3\t2214\t6556\t7014\texhausted','99\t2214\t6556\t7014\texhausted',1))
            with self.assertRaises(ValueError):check(paths)
            p.write_text(initial);check(paths)


if __name__=='__main__':unittest.main(verbosity=2)
