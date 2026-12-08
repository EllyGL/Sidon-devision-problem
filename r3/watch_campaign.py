"""Read-only wait for a checked witness, a finished audit, or a concrete operator fault.
Run on the allocated node. Does not launch work or change the instance power state.
"""
from pathlib import Path
import argparse,json,sys,time
p=argparse.ArgumentParser();p.add_argument('--seconds',type=int,default=86400);p.add_argument('--interval',type=int,default=45);a=p.parse_args();start=time.monotonic();r=Path('full-two');g=Path('gpu-casechecks')
while True:
    if (r/'VERIFIED-WITNESS.json').is_file(): print('WITNESS',flush=True);break
    stats=None
    if (g/'summary.json').is_file():stats=json.loads((g/'summary.json').read_text())
    if stats and stats.get('errors'):print('GPU_AUDIT_ERROR',stats,flush=True);sys.exit(2)
    if (g/'FULLY_VERIFIED').is_file() and (r/'final-ledger-audit.json').is_file():print('FULLY_VERIFIED',stats,flush=True);break
    if Path('finish-two.log').is_file():
        msg=Path('finish-two.log').read_text(errors='replace')[-1000:]
        if 'Traceback' in msg or 'operator check' in msg or 'CalledProcessError' in msg: print('COVERAGE_FAULT',msg,flush=True);sys.exit(2)
    if time.monotonic()-start>a.seconds:print('MONITOR_WINDOW_ENDED',stats,flush=True);break
    time.sleep(a.interval)
