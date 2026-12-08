"""Allocated-host follow-up: ensure completed attempts cover the entire canonical census.
Never marks budgets as done. Does not shut down a host or start outside jobs.
"""
import json,pathlib,subprocess,sys,time
p=pathlib.Path('full-two');py=sys.executable
# One sweep only after the previous sweep has closed. Abort rather than opening a competing task.
end=time.monotonic()+36*3600
while not (p/'sweep-audit.json').is_file():
    if (p/'VERIFIED-WITNESS.json').is_file():
        subprocess.run([py,'sidon82/verify.py','--n','82',str(p/'VERIFIED-WITNESS.json')],check=True);sys.exit(0)
    if time.monotonic()>end:sys.exit('operator check needed: primary sweep not closed within 36 hours')
    time.sleep(60)
for lim in (600,1800):
    if (p/'VERIFIED-WITNESS.json').is_file():break
    check=subprocess.run([py,'run_full_two_cert.py','--mode','audit','--root',str(p)],capture_output=True,text=True,check=True); print(check.stdout.strip(),flush=True)
    if not json.loads(check.stdout)['remaining']:break
    subprocess.run([py,'run_full_two_cert.py','--mode','run','--root',str(p),'--exe','./price-cert','--workers','16','--per-case',str(lim),'--passes','10'],check=True)
if (p/'VERIFIED-WITNESS.json').is_file():
    subprocess.run([py,'sidon82/verify.py','--n','82',str(p/'VERIFIED-WITNESS.json')],check=True)
else:
    with (p/'final-ledger-audit.json').open('w') as out:
        subprocess.run([py,'audit_campaign.py','sidon82/r2/four/r82.bin',str(p),'--require-full'],stdout=out,check=True)
    print('full ledger audited. Mathematical claim still requires certificate checking.',flush=True)
