"""Executar com python3 bench.py DIRETORIO_NOVO, em um volume com espaço livre."""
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
from pathlib import Path
from time import perf_counter_ns as clock

ROOT = Path(__file__).resolve().parent
BLOCKS = 128
SIZE = 32768


def reference(data):
    h = 2166136261
    for value in data:
        h = ((h ^ value) * 16777619) & 0xffffffff
    return h


def trace(length, cycles=4):
    return ([2] * length + [8] * length) * cycles


def train(histories):
    pairs = [(x, y) for hist in histories for x, y in zip(hist, hist[2:])]
    return {x: statistics.mode(y for old, y in pairs if old == x) for x in (2, 8)}


def run(folder, scratch):
    lib = scratch / 'kernel.so'
    subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-shared', '-fPIC', str(ROOT / 'kernel.c'), '-o', str(lib)], check=True)
    kernel = ct.CDLL(str(lib)).digest_batch
    kernel.argtypes = [ct.c_int] * 4 + [ct.POINTER(ct.c_uint32)]
    rng = random.Random(117)
    data = rng.randbytes(BLOCKS * SIZE)
    path = scratch / 'input'
    path.write_bytes(data)
    fd = os.open(path, os.O_RDONLY)
    refs = [reference(data[i:i+SIZE]) for i in range(0, len(data), SIZE)]
    buf = (ct.c_uint32 * 8)()

    def batch(first, n):
        if kernel(fd, first, n, BLOCKS, buf):
            raise OSError('leitura incompleta')

    samples = []
    for i in range(128):
        start = clock()
        batch(i, 8)
        samples.append((clock() - start) / 8)
    unit = int(statistics.median(samples))
    learned = train([trace(1), trace(2, 12), trace(2, 13)])
    # Traços de treino favorecem a inversão após duas janelas.
    scenarios = {f'R{r}': trace(r) for r in [2, 9, 10, 11]}
    scenarios['irregular'] = sum(([2 if j % 2 == 0 else 8] * n
                                  for j, n in enumerate([3, 11, 1, 4, 8, 2, 5, 7])), [])
    with (folder / 'windows.csv').open('w') as f:
        w = csv.writer(f)
        w.writerow('rep scenario policy window capacity batch switch setup_ns elapsed_ns budget_ns accepted valid_blocks unit_ns'.split())
        for rep in range(7):
            jobs = [(s, p) for s in scenarios for p in ('small', 'large', 'delay', 'learned')]
            rng.shuffle(jobs)
            for s, p in jobs:
                hist = scenarios[s]
                first = 0
                previous = None
                for t, cap in enumerate(hist):
                    observation = hist[t-2] if t >= 2 else 2
                    n = {'small': 2, 'large': 8, 'delay': observation,
                         'learned': learned[observation]}[p]
                    switched = previous is not None and n != previous
                    budget = unit * (4 if cap == 2 else 12)
                    start = clock()
                    if switched:
                        batch(first, 2)  # custo imposto de reconfiguração
                    after_setup = clock()
                    batch(first, n)
                    elapsed = clock() - start
                    if list(buf[:n]) != [refs[(first+j) % BLOCKS] for j in range(n)]:
                        raise RuntimeError('digest divergente')
                    valid = n if elapsed <= budget else 0
                    w.writerow((rep, s, p, t, cap, n, int(switched), after_setup-start,
                                elapsed, budget, int(bool(valid)), valid, unit))
                    first += valid
                    previous = n

    def recovery(name, adaptive, conditional, cut, when):
        db = scratch / 'state.db'
        with sqlite3.connect(db) as con:
            con.execute('create table blocks(id integer primary key, digest integer)')
        con.close()

        def worker(crash):
            con = sqlite3.connect(db)
            con.execute('pragma synchronous=FULL')
            first = con.execute('select count(*) from blocks').fetchone()[0]
            while first < BLOCKS:
                low = (first // 16) % 2 == 0
                n = min(2 if adaptive and low else 8, BLOCKS - first)
                interval = 2 if conditional and low else 8
                batch(first, n)
                con.executemany('insert into blocks values (?,?)', enumerate(buf[:n], first))
                first += n
                if crash and first == cut and when == 'before':
                    os.kill(os.getpid(), signal.SIGKILL)
                if first % interval == 0 or first == BLOCKS:
                    con.commit()
                if crash and first == cut and when == 'after':
                    os.kill(os.getpid(), signal.SIGKILL)
            con.close()

        start = clock()
        pid = os.fork()
        if pid == 0:
            try:
                worker(True)
            except BaseException:
                os._exit(1)
            os._exit(0)
        _, status = os.waitpid(pid, 0)
        if os.waitstatus_to_exitcode(status) != -signal.SIGKILL:
            raise RuntimeError('interrupção ausente')
        with sqlite3.connect(db) as con:
            saved = con.execute('select count(*) from blocks').fetchone()[0]
        con.close()
        worker(False)
        elapsed = clock() - start
        with sqlite3.connect(db) as con:
            rows = con.execute('select id,digest from blocks order by id').fetchall()
        con.close()
        if rows != list(enumerate(refs)):
            raise RuntimeError('saída recuperada divergente')
        db.unlink()
        return name, cut, when, saved, cut-saved, elapsed

    with (folder / 'recovery.csv').open('w') as f:
        w = csv.writer(f)
        w.writerow('policy cut phase persisted replayed elapsed_ns'.split())
        for cut in (8, 16, 24, 72):
            for when in ('before', 'after'):
                for name, adaptive, conditional in [('fixed', False, False),
                        ('batch_only', True, False), ('checkpoint_only', False, True),
                        ('joint', True, True)]:
                    w.writerow(recovery(name, adaptive, conditional, cut, when))
    os.close(fd)
    print('unidade ns', unit, 'política congelada', learned)


if __name__ == '__main__':
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        run(folder, Path(tmp))
