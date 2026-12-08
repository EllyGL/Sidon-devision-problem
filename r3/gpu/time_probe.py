"""Linux stdlib substitute for /usr/bin/time in a stripped-down container."""
import argparse, json, resource, subprocess, sys, time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('outfile');p.add_argument('args',nargs=argparse.REMAINDER);a=p.parse_args();t=time.monotonic();rc=subprocess.call(a.args);u=resource.getrusage(resource.RUSAGE_CHILDREN);result={'cmd':a.args,'exit':rc,'wall_s':time.monotonic()-t,'cpu_user_s':u.ru_utime,'cpu_sys_s':u.ru_stime,'peak_kib':u.ru_maxrss};Path(a.outfile).write_text(json.dumps(result));print(json.dumps(result));sys.exit(rc)
