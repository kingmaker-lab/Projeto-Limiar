"""Uso em Linux: python3 continuous.py NOVA_PASTA"""
import csv
import ctypes as ct
import os
import random
import signal
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from bench import BLOCKS, ROOT, SIZE, reference

WINDOW = 1.5
RATE = 20
PASSES = (1, 32, 64, 128)
ROUNDS = 7


def until(deadline):
    remaining = deadline - time.monotonic()
    if remaining > 0:
        time.sleep(remaining)


def stop(pid):
    os.kill(pid, signal.SIGKILL)
    if os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) != -signal.SIGKILL:
        raise RuntimeError('executor terminou inesperadamente')


def trial(db, digest, fd, passes, joint, offsets, refs):
    con = sqlite3.connect(db)
    con.execute('create table blocks(id integer primary key, digest integer)')
    con.close()

    def launch():
        pid = os.fork()
        if pid:
            return pid
        try:
            con = sqlite3.connect(db)
            con.execute('pragma synchronous=FULL')
            i = con.execute('select count(*) from blocks').fetchone()[0]
            out = (ct.c_uint32 * 8)()
            while True:
                size = 2 if joint and (i//16)%2 == 0 else 8
                for _ in range(passes):
                    if digest(fd, i, size, BLOCKS, out):
                        raise OSError('falha de leitura')
                con.executemany('insert into blocks values (?,?)', enumerate(out[:size], i))
                con.commit()
                i += size
        finally:
            os._exit(1)

    start = time.monotonic()
    cutoff = start + WINDOW
    pid = launch()
    kills = 0
    try:
        for offset in offsets:
            until(start + offset)
            if time.monotonic() >= cutoff:
                break
            stop(pid)
            pid = None
            kills += 1
            if time.monotonic() >= cutoff:
                break
            pid = launch()
        until(cutoff)
    finally:
        end = time.monotonic()
        if pid is not None:
            stop(pid)
    con = sqlite3.connect(db)
    rows = con.execute('select id,digest from blocks order by id').fetchall()
    con.close()
    if any(i != k or h != refs[k % BLOCKS] for k, (i, h) in enumerate(rows)):
        raise ValueError('prefixo divergente')
    db.unlink()
    return len(rows), kills, round((end-cutoff)*1e6)


def main(folder, schedules=None):
    folder.mkdir(exist_ok=False)
    rng = random.Random(301127)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        scratch = Path(tmp)
        lib = scratch/'digest.so'
        subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',
                        str(ROOT/'kernel.c'),'-o',str(lib)], check=True)
        digest = ct.CDLL(str(lib)).digest_batch
        digest.argtypes = [ct.c_int]*4 + [ct.POINTER(ct.c_uint32)]
        data = random.Random(117).randbytes(SIZE*BLOCKS)
        refs = [reference(data[i:i+SIZE]) for i in range(0,len(data),SIZE)]
        path = scratch/'input'
        path.write_bytes(data)
        with path.open('rb') as source, (folder/'runs.csv').open('w') as f, (folder/'events.csv').open('w') as e:
            w, events = csv.writer(f), csv.writer(e)
            w.writerow('round passes ns_block policy planned_kills kills persisted cutoff_lag_us'.split())
            events.writerow(['round','offset_s'])
            for rep in range(ROUNDS):
                offsets = []
                if schedules is None:
                    t = rng.expovariate(RATE)
                    while t < WINDOW:
                        offsets.append(t)
                        t += rng.expovariate(RATE)
                else:
                    offsets = schedules[rep]
                events.writerows((rep,t) for t in offsets)
                levels = list(PASSES)
                rng.shuffle(levels)
                for passes in levels:
                    samples = []
                    out = (ct.c_uint32*8)()
                    for first in range(0, 48, 8):
                        start = time.perf_counter_ns()
                        for _ in range(passes):
                            if digest(source.fileno(), first, 8, BLOCKS, out):
                                raise OSError('calibração')
                        samples.append((time.perf_counter_ns()-start)/8)
                    unit = round(statistics.median(samples))
                    policies = ['fixed', 'joint']
                    rng.shuffle(policies)
                    for policy in policies:
                        count, kills, lag = trial(scratch/'state.db', digest, source.fileno(),
                                                 passes, policy=='joint', offsets, refs)
                        w.writerow([rep,passes,unit,policy,len(offsets),kills,count,lag])
                        f.flush()


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
