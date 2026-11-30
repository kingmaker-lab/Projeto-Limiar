"""Uso: python3 failure_rate.py PASTA_NOVA"""
import csv
import ctypes as ct
import multiprocessing as mp
import os
import random
import signal
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

from bench import BLOCKS, ROOT, SIZE, reference

SEED = 301126
RATES = (0, 5, 20, 50, 100)
LIMIT = 16
ROUNDS = 7


def work(db, fd, kernel, joint, computed):
    con = sqlite3.connect(db)
    con.execute('pragma synchronous=FULL')
    first = con.execute('select count(*) from blocks').fetchone()[0]
    out = (ct.c_uint32 * 8)()
    while first < BLOCKS:
        size = 2 if joint and (first // 16) % 2 == 0 else 8
        if kernel(fd, first, size, BLOCKS, out):
            raise OSError('falha de leitura')
        computed.value += size
        con.executemany('insert into blocks values (?,?)', enumerate(out[:size], first))
        con.commit()
        first += size
    con.close()


def trial(ctx, db, fd, kernel, joint, offsets, refs):
    con = sqlite3.connect(db)
    con.execute('create table blocks(id integer primary key, digest integer)')
    con.close()
    computed = ctx.RawValue('I', 0)
    sent = 0
    deadlines_seen = 0
    start = perf_counter_ns()
    while True:
        p = ctx.Process(target=work, args=(db, fd, kernel, joint, computed))
        p.start()
        if deadlines_seen < len(offsets):
            delay = (offsets[deadlines_seen] - (perf_counter_ns()-start)) / 1e9
            p.join(max(0, delay))
            if p.is_alive():
                p.kill()
                deadlines_seen += 1
        p.join()
        status = p.exitcode
        p.close()
        if status == 0:
            break
        if status != -signal.SIGKILL:
            raise RuntimeError(f'worker terminou com status {status}')
        sent += 1
    elapsed = perf_counter_ns()-start
    with sqlite3.connect(db) as con:
        rows = con.execute('select id,digest from blocks order by id').fetchall()
    con.close()
    if rows != list(enumerate(refs)):
        raise RuntimeError('falha de integridade')
    db.unlink()
    return sent, computed.value-BLOCKS, elapsed, BLOCKS*1e9/elapsed


def main(folder):
    folder.mkdir(exist_ok=False)
    ctx = mp.get_context('fork')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        scratch = Path(tmp)
        lib = scratch/'kernel.so'
        subprocess.run(['cc', '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-shared', '-fPIC', str(ROOT/'kernel.c'), '-o', str(lib)], check=True)
        kernel = ct.CDLL(str(lib)).digest_batch
        kernel.argtypes = [ct.c_int]*4 + [ct.POINTER(ct.c_uint32)]
        data = random.Random(117).randbytes(BLOCKS*SIZE)
        path = scratch/'input'
        path.write_bytes(data)
        refs = [reference(data[i:i+SIZE]) for i in range(0, len(data), SIZE)]
        rng = random.Random(SEED)
        with path.open('rb') as source, (folder/'runs.csv').open('w') as results, (folder/'schedule.csv').open('w') as schedule:
            writer = csv.writer(results)
            events = csv.writer(schedule)
            writer.writerow('round rate_hz policy kills repeated_blocks elapsed_ns correct_blocks_s'.split())
            events.writerow('round rate_hz event offset_ns'.split())
            for rep in range(ROUNDS):
                rates = list(RATES)
                rng.shuffle(rates)
                for rate in rates:
                    offsets = []
                    t = 0
                    if rate:
                        for event in range(LIMIT):
                            t += round(rng.expovariate(rate)*1e9)
                            offsets.append(t)
                            events.writerow((rep, rate, event, t))
                    policies = ['fixed','joint']
                    rng.shuffle(policies)
                    for policy in policies:
                        metrics = trial(ctx, scratch/'state.db', source.fileno(), kernel,
                                        policy == 'joint', offsets, refs)
                        writer.writerow((rep, rate, policy, *metrics))
                        results.flush()


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
