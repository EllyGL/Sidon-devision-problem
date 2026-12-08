"""Tests certificate selection and corruption rejection without GPU or workspace writes."""
import csv,gzip,hashlib,struct,tempfile,unittest
from pathlib import Path
from audit_chunk import select,bundle
HERE=Path(__file__).resolve().parent

class Certificate(unittest.TestCase):
 def test_reference_archive(self):
  m=HERE.parent.parent/'r2/global/sample2.tsv';lines={l.split(b'\t')[0].decode():l for l in m.read_bytes().splitlines()};raw=gzip.decompress((HERE.parent/'twoedge/sample2.cert.gz').read_bytes())
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);c=p/'run1.cert';c.write_bytes(raw);led=p/'run1.tsv';led.write_text('case\tstatus\n'+''.join(k+'\texhausted\n' for k in lines));chosen=select(p,lines);self.assertEqual(set(chosen),set(lines));_,o=bundle(p,lines,lines,chosen,'bundle');self.assertEqual(o.read_bytes(),raw)
   c.write_bytes(raw[:-1]);self.assertRaises(ValueError,select,p,lines);c.write_bytes(raw);led.write_text('case\tstatus\n');self.assertRaises(ValueError,select,p,lines)

if __name__=='__main__':unittest.main(verbosity=2)
