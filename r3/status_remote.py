"""Summarize live journals without treating partially written lines or unvisited cases as completed."""
from pathlib import Path
import argparse,csv,json,time,os

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('.'));p.add_argument('--out');a=p.parse_args();base=a.root;at=time.time()
    vals={'unix_time':at}
    f3=base/'full-three';srows=0;fin=0;three_hits=[]
    for log in sorted(f3.glob('*.tsv')):
        with log.open('rb') as f:
            f.seek(0,2);size=f.tell();f.seek(max(0,size-8192));lines=f.read().splitlines()
        if size and lines:
            try: sid=int(log.stem)
            except ValueError: continue
            for line in reversed(lines):
                if line.startswith(b'# COMPLETE '): fin+=1; continue
                cells=line.split(b'\t');
                if len(cells)==9 and cells[0].isdigit() and cells[4] in [b'exhausted',b'witness']:
                    if cells[4]==b'witness':three_hits.append(log.stem)
                    srows+=(int(cells[0])-sid)//64+1;break
    vals.update(t3_reported_rows=srows,t3_complete_footers=fin,t3_candidate_shards=three_hits,t3_total=6769011)
    f2=base/'full-two';live=done=budgets=0;hits=[]; finished_parts=0
    for part in sorted(f2.glob('part[0-9]*')):
        if not part.is_dir():continue
        ids=set()
        for f in part.glob('run*.tsv'):
            with f.open() as fp:
                for row in csv.DictReader(fp,delimiter='\t'):
                    if row.get('seconds') is None:continue
                    if row.get('status')=='exhausted':ids.add(row['case'])
                    elif row.get('status')=='witness':hits.append(row['case'])
                    elif row.get('status')=='budget':budgets+=1
        done+=len(ids)
        if (part/'status.json').exists():finished_parts+=1
        else:live+=1
    vals.update(t2_exhausted_unique=done,t2_budget_records=budgets,t2_candidate_ids=hits,t2_total=1142922,t2_closed_chunks=finished_parts,t2_started_unclosed_chunks=live)
    print(json.dumps(vals,indent=2));
    if a.out:Path(a.out).write_text(json.dumps(vals,indent=2))
if __name__=='__main__':main()
