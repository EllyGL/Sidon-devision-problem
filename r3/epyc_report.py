"""Verify all completions in the first EPYC pilot against their input IDs and records."""
import csv, io, json, hashlib, tarfile
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main():
    with tarfile.open(HERE/'epyc-pilot.tgz') as t:
        files=t.getnames(); root='sidon82/autodl-pilot/';s=json.load(t.extractfile(root+'summary.json'));ids=set();count=Counter(); missing=[]
        for j in s['jobs']:
            base=root+str(j['shard'])+'/'; cases={l.split('\t',1)[0]:l for l in t.extractfile(base+'cases.tsv').read().decode('utf-8-sig').splitlines()}; rs=list(csv.DictReader(io.StringIO(t.extractfile(base+'results.tsv').read().decode()),delimiter='\t'))
            assert len(rs)==len(cases)==256 and not ids.intersection(cases) and set(r['id'] for r in rs)==cases.keys();ids.update(cases)
            for r in rs:
                count[r['status']]+=1
                if r['status']=='budget':missing.append(cases[r['id']])
        print('workers',s['workers_used'],'wall_s',s['wall_s'],'unique',len(ids),'statuses',dict(count));return missing
if __name__=='__main__':main()
