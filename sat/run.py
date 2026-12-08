"""Run one single-threaded CaDiCaL195 search locally in a worker with a deadline.
The parent is an idle watchdog (no solver), and logs even hard timeouts.
Requires python-sat (worker) and psutil (for affinity, RSS and OS metadata).
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

import psutil
from encode import clauses, header, line, shape, validate, var


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def dump(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def peak_working_set(info):
    # On Windows use OS-maintained exact lifetime peak; POSIX uses sampling.
    return getattr(info, 'peak_wset', info.rss)


def worker(a):
    import pysat
    import pysolvers
    from pysat.solvers import Cadical195
    base = Path(a.out)
    proc = psutil.Process()
    if a.cpu is not None:
        proc.cpu_affinity([a.cpu])
        if proc.cpu_affinity() != [a.cpu]:
            raise RuntimeError('worker affinity failed')
    # CaDiCaL195 solves synchronously in the caller; Windows may create idle DLL
    # loader/runtime threads. Record per-thread CPU times instead of counting them
    # as parallel SAT solvers.
    thread_cpu = lambda: [t._asdict() for t in proc.threads()]
    nvars, nclauses, collisions = shape(a.n, a.k)
    data = dict(n=a.n, k=a.k, status='ENCODING', solver='CaDiCaL 1.9.5 (Cadical195)',
                python_sat_version=pysat.__version__, native_module_sha256=sha(Path(pysolvers.__file__)),
                python=sys.version, executable=sys.executable, platform=platform.platform(),
                machine=platform.machine(), cpu=platform.processor(), logical_cpu=psutil.cpu_count(),
                psutil_version=psutil.__version__, worker_affinity=proc.cpu_affinity(), affinity_pinned=a.cpu is not None,
                worker_threads_at_start=proc.num_threads(), os_thread_cpu_at_start=thread_cpu(),
                solver_threads=1, seed=a.seed, conflict_limit=a.conflicts, wall_limit_s=a.seconds,
                proof_enabled=a.proof, cnf_variables=nvars, cnf_clauses=nclauses, collision_pairs=collisions,
                score_hints=False, fixed_colors=False, input='n,k only', solver_options={'seed':a.seed},
                time_begin_utc=utc())
    dump(base/'worker.json', data)
    with Cadical195(with_proof=a.proof) as s:
        s.configure({'seed':a.seed})
        start = time.perf_counter()
        h = hashlib.sha256(header(a.n, a.k)); count = 0
        for cl in clauses(a.n, a.k):
            h.update(line(cl)); count += 1
            s.add_clause(cl)
        if count != nclauses:
            raise RuntimeError('encoder count mismatch')
        data.update(encode_load_s=time.perf_counter()-start, dimacs_sha256=h.hexdigest(), status='SEARCHING')
        dump(base/'worker.json', data)
        s.conf_budget(a.conflicts)
        begin = time.perf_counter(); begin_cpu = time.process_time()
        found = s.solve_limited()
        data.update(solve_wall_s=time.perf_counter()-begin, solve_cpu_s=time.process_time()-begin_cpu,
                    solver_counters=s.accum_stats(), time_solve_end_utc=utc(), os_thread_cpu_at_end=thread_cpu())
        if found is True:
            model = set(lit for lit in s.get_model() if lit > 0)
            part = [[i for i in range(1,a.n+1) if var(i,c,a.k) in model] for c in range(1,a.k+1)]
            dump(base/'partition.json', part)
            data.update(status='SAT_CANDIDATE', partition_file='partition.json')
        elif found is False:
            # This status, by itself, is deliberately not a certified conclusion.
            data.update(status='SOLVER_REPORTED_UNSAT_UNVERIFIED')
            if a.proof:
                proof = (('\n'.join(s.get_proof()) + '\n').encode('ascii'))
                (base/'proof.drat').write_bytes(proof)
                data.update(proof_file='proof.drat', proof_sha256=hashlib.sha256(proof).hexdigest())
        else:
            data.update(status='UNKNOWN_CONFLICT_LIMIT')
        data['peak_worker_bytes'] = peak_working_set(proc.memory_info())
        dump(base/'worker.json', data)


def run(a):
    path = Path(a.out)
    path.mkdir(parents=True, exist_ok=False)  # Avoid clobbering previously reported results.
    cmd = [sys.executable, str(Path(__file__).resolve()), str(a.n), str(a.k), '--out', str(path.resolve()),
           '--seed', str(a.seed), '--conflicts', str(a.conflicts), '--seconds', str(a.seconds),
           '--worker'] + (['--cpu', str(a.cpu)] if a.cpu is not None else []) + (['--proof'] if a.proof else [])
    record = {'time_begin_utc': utc(), 'command': [sys.executable, *sys.argv], 'worker_command': cmd,
              'cwd': os.getcwd(), 'pythonhashseed': '0', 'deadline_s': a.seconds,
              'peak_method': 'OS lifetime peak working set (Windows)' if os.name == 'nt' else 'sampled RSS (0.20s)',
              'peak_scope': 'solver worker process, including interpreter, encoder and native backend',
              'source_sha256': {f:sha(Path(__file__).with_name(f)) for f in ['run.py','encode.py']}}
    start = time.monotonic()
    with (path/'console.txt').open('wb') as log:
        child = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env={**os.environ, 'PYTHONHASHSEED': '0'})
        proc = psutil.Process(child.pid)
        peak = 0; deadline = start + a.seconds; killed = False
        while True:
            try:
                peak = max(peak, peak_working_set(proc.memory_info()))
            except psutil.NoSuchProcess:
                pass
            if child.poll() is not None:
                break
            left = deadline - time.monotonic()
            if left <= 0:
                child.kill(); child.wait(); killed = True
                break
            try:
                child.wait(timeout=min(left, 0.2))
            except subprocess.TimeoutExpired:
                pass
        elapsed = time.monotonic()-start
    worker_log = (path/'worker.json')
    try:
        data = read(worker_log)
    except (OSError, ValueError):
        data = {}
    record.update(data)
    record.update(time_end_utc=utc(), total_wall_s=elapsed, exit_code=child.returncode, killed_at_deadline=killed,
                  peak_worker_bytes=max(peak, data.get('peak_worker_bytes',0)))
    if killed:
        record['status'] = 'UNKNOWN_WALL_LIMIT'
        if 'solve_wall_s' not in record:
            record['solver_counters'] = None  # unavailable on hard termination
    elif child.returncode != 0:
        record['status'] = 'WORKER_ERROR'
    dump(path/'run.json', record)
    print(json.dumps({x:record.get(x) for x in ['status','total_wall_s','peak_worker_bytes','solver_counters']}))
    return 1 if record.get('status') == 'WORKER_ERROR' else 0


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('n', type=int); p.add_argument('k', type=int)
    p.add_argument('--out', required=True)
    p.add_argument('--seed', type=int, required=True)
    p.add_argument('--conflicts', type=int, required=True)
    p.add_argument('--seconds', type=int, required=True)
    p.add_argument('--cpu', type=int, help='optional affinity pin; single solver thread regardless')
    p.add_argument('--proof', action='store_true', help='capture proof in memory; intended for small instances')
    p.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    a=p.parse_args()
    validate(a.n, a.k)
    if a.conflicts < 1 or a.seconds < 1 or not (0 <= a.seed <= 2**31-1):
        p.error('provide positive budgets and a nonnegative signed 32-bit seed')
    sys.exit(worker(a) if a.worker else run(a))
