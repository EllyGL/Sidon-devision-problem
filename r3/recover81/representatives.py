"""Emit validated [81] representatives and check all direct endpoint attachments."""
import argparse,json,hashlib
from pathlib import Path
from audit import key,validate

def collisions(group,p):
    old={x+y for j,x in enumerate(group) for y in group[j:]}
    new={p+x for x in group}|{p+p}
    return sorted(old&new)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('results',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--expected',type=int,default=5);a=ap.parse_args();groups={}
    for f in sorted(a.results.glob('*.jsonl')):
        for line in f.read_text(encoding='utf-8-sig').splitlines():
            row=json.loads(line);validate(row['parts']);groups.setdefault(key(row['parts']),set()).add(row['case'])
    if len(groups)!=a.expected:raise ValueError(f'expected {a.expected} reps, got {len(groups)}')
    result=[];hits=0
    for parts,indices in sorted(groups.items()):
        data=json.dumps(parts,separators=(',',':')).encode();ends=[]
        for p in (0,82):
            for j,g in enumerate(parts):
                repeats=collisions(g,p);hits+=not repeats;ends.append({'point':p,'group':j,'equal_sums':repeats})
        result.append({'case':sorted(indices),'sha256':hashlib.sha256(data).hexdigest(),'parts':parts,'direct_extensions':ends})
    a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(f'{len(groups)} valid representatives; {16*len(groups)} direct attachments; {hits} valid [82] extensions')
if __name__=='__main__':main()
