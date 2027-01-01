"""Pilot only. No automatic retries or unattended scheduling."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent


def model():
    return next((line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                 if line.startswith('model name')), 'unknown')


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def design(seed, blocks, check_only=False):
    yield dict(block=0, cap=0, fault=True, protected=False)
    if check_only:
        return
    arms = [(cap,f) for cap in (0,150,200) for f in (False,True)]
    rng = random.Random(seed)
    # Randomized Latin square. Each arm occurs once per block and once in each
    # position in a full cycle of six blocks.
    for first in range(1,blocks+1,6):
        rng.shuffle(arms)
        positions = rng.sample(range(6),6)
        for j,offset in enumerate(rng.sample(range(6),6)):
            if first+j > blocks:
                return
            for pos in positions:
                cap,fault = arms[(pos+offset)%6]
                yield dict(block=first+j, cap=cap, fault=fault, protected=True)


def sensors():
    result = {}
    for p in Path('/sys/class/thermal').glob('thermal_zone*/type'):
        tag = p.read_text().strip()
        if tag in ('TCPU','x86_pkg_temp'):
            result[tag] = int(p.with_name('temp').read_text()) / 1000
    if not result or not all(0 < t < 120 for t in result.values()):
        raise RuntimeError('sensor indisponível ou inválido')
    return result


def ticks():
    arr = list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
    return arr[3],sum(arr)


def gate(record):
    samples = [sensors()]
    record['preflight'] = samples
    if max(samples[-1].values()) > 79:
        return 'hot_before'
    idle,total = ticks()
    for _ in range(6):
        time.sleep(.5)
        samples.append(sensors())
        if max(samples[-1].values()) > 79:
            return 'hot_before'
    i,t = ticks()
    record['idle_fraction'] = (i-idle)/max(t-total,1)
    if record['idle_fraction'] < .8:
        return 'busy_before'


def stop(proc):
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid,signal.SIGTERM)
        proc.wait(timeout=1)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGKILL)
            proc.wait()


def observe(folder, arm, seconds, local):
    row = dict(**arm,utc=utc(),load1=os.getloadavg()[0],thermal=[])
    proc = None
    try:
        if local:
            reason = gate(row)
            if reason:
                return dict(row,status=reason)
        args = [sys.executable, '-B', str(HERE/'trial.py'), str(folder), str(seconds),
                str(arm['cap']), str(int(arm['fault'])), str(int(arm['protected']))]
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            start = time.monotonic()
            proc = subprocess.Popen(args,stdout=out,stderr=err,start_new_session=True)
            reason = None
            while proc.poll() is None:
                elapsed = time.monotonic()-start
                if local:
                    sample = sensors()
                    row['thermal'].append([round(elapsed,4), sample])
                    if max(sample.values()) >= 85:
                        reason = 'thermal_abort'
                if elapsed > seconds + 15:
                    reason = 'timeout'
                if reason:
                    stop(proc)
                    break
                time.sleep(.08)
            row['returncode'] = proc.returncode
            out.seek(0)
            err.seek(0)
            if reason or proc.returncode:
                return dict(row,status=reason or 'trial_error',error=err.read().decode(errors='replace'),
                            partial=out.read().decode(errors='replace'))
            row.update(json.load(out))
            return dict(row,status='ok')
    except (Exception,KeyboardInterrupt) as exc:
        return dict(row,status='interrupted',error=repr(exc))
    finally:
        stop(proc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('directory',type=Path)
    ap.add_argument('--mode',required=True,choices=['cloud','n4020'])
    ap.add_argument('--supervised-idle',action='store_true')
    ap.add_argument('--seed',type=int,default=20270101)
    ap.add_argument('--blocks',type=int,choices=range(1,19),default=1)
    ap.add_argument('--seconds',type=int,choices=range(3,31),default=4)
    args = ap.parse_args()
    local = args.mode == 'n4020'
    if (not local and 'N4020' in model()) or (local and (not args.supervised_idle or 'N4020' not in model())):
        ap.error('No N4020, use --mode n4020 --supervised-idle somente sob supervisão e ocioso.')
    folder = args.directory.resolve()
    folder.mkdir()
    order = list(design(args.seed,args.blocks))
    metadata = dict(utc=utc(),mode=args.mode,seed=args.seed,seconds=args.seconds,
                    blocks=args.blocks,schedule=order,model=model(),kernel=platform.release(),
                    cpu_affinity=len(os.sched_getaffinity(0)),python=platform.python_version(),
                    sqlite=sqlite3.sqlite_version,fs_block_bytes=os.statvfs(folder).f_frsize,
                    filesystem=subprocess.getoutput('stat -f -c %T .'),
                    sources={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest()
                             for n in ['trial.py','run.py','analyze.py']})
    (folder/'meta.json').write_text(json.dumps(metadata,indent=2)+'\n')
    with (folder/'raw.jsonl').open('x') as log:
        for k,arm in enumerate(order):
            r = observe(folder,arm,args.seconds,local)
            print(json.dumps(dict(index=k,**r),separators=(',',':')),file=log,flush=True)
            os.fsync(log.fileno())
            print(k,arm['block'],arm['cap'],int(arm['fault']),r['status'],flush=True)
            if r['status'] != 'ok':
                raise SystemExit('Stopped. See raw.jsonl.')
            want = [] if arm['protected'] else [61]
            if r['missing'] or r['unexpected'] or r['extra'] != want:
                raise SystemExit('Integrity mismatch. See raw.jsonl.')


if __name__ == '__main__':
    main()
