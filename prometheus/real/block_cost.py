"""Uso: python3 block_cost.py PASTA_NOVA"""
import csv
import ctypes as ct
import multiprocessing as mp
import random
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

from bench import BLOCKS, ROOT, SIZE, reference
from failure_rate import LIMIT, ROUNDS, trial

PASSES = (1, 32, 128)
RATE = 20


def main(folder):
    with (ROOT / 'rates-n4020/schedule.csv').open() as f:
        events = [r for r in csv.DictReader(f) if int(r['rate_hz']) == RATE]
    schedules = [[int(r['offset_ns']) for r in events if int(r['round']) == rep]
                 for rep in range(ROUNDS)]
    if any(len(s) != LIMIT or s != sorted(s) for s in schedules):
        raise ValueError('cronograma incompleto')
    folder.mkdir(exist_ok=False)
    rng = random.Random(117)
    data = rng.randbytes(BLOCKS * SIZE)
    refs = [reference(data[i:i+SIZE]) for i in range(0, len(data), SIZE)]
    ctx = mp.get_context('fork')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        scratch = Path(tmp)
        lib = scratch / 'kernel.so'
        subprocess.run(['cc', '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-shared', '-fPIC', str(ROOT / 'kernel.c'), '-o', str(lib)], check=True)
        digest = ct.CDLL(str(lib)).digest_batch
        digest.argtypes = [ct.c_int]*4 + [ct.POINTER(ct.c_uint32)]
        path = scratch / 'input'
        path.write_bytes(data)
        with path.open('rb') as source, (folder / 'runs.csv').open('w') as f:
            writer = csv.writer(f)
            writer.writerow('round passes rate_hz policy calibrated_ns_block kills repeated_blocks elapsed_ns correct_blocks_s'.split())
            for rep, offsets in enumerate(schedules):
                jobs = [(n, rate) for n in PASSES for rate in (0, RATE)]
                rng.shuffle(jobs)
                for passes, rate in jobs:
                    def kernel(fd, first, size, blocks, out):
                        for _ in range(passes):
                            if digest(fd, first, size, blocks, out):
                                return -1
                        return 0

                    buf = (ct.c_uint32 * 8)()
                    samples = []
                    for first in range(0, 64, 8):
                        start = perf_counter_ns()
                        if kernel(source.fileno(), first, 8, BLOCKS, buf):
                            raise OSError('calibração interrompida')
                        samples.append((perf_counter_ns()-start)/8)
                    unit = round(statistics.median(samples))
                    policies = ['fixed', 'joint']
                    rng.shuffle(policies)
                    for policy in policies:
                        metrics = trial(ctx, scratch / 'state.db', source.fileno(), kernel,
                                        policy == 'joint', offsets if rate else [], refs)
                        writer.writerow((rep, passes, rate, policy, unit, *metrics))
                        f.flush()


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
