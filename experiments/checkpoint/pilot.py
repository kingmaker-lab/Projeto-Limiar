"""Linux, Python 3. Rode: python3 pilot.py PASTA_NOVA"""
import csv
import hashlib
import os
import random
import signal
import sqlite3
import statistics
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns as clock

BLOCK = 32768
BLOCKS = 8
SEED = 301130


def compute(data, passes):
    # Deriva uma chave por bloco com SHA-256, mantendo a entrada idêntica no par.
    return hashlib.pbkdf2_hmac("sha256", data, b"checkpoint-pilot", passes)


def worker(db, inputs, passes, extra, crash):
    con = sqlite3.connect(db)
    con.execute("pragma synchronous=FULL")
    first = con.execute("select count(*) from blocks").fetchone()[0]
    for i in range(first, BLOCKS):
        con.execute("insert into blocks values (?, ?)", (i, compute(inputs[i], passes)))
        if extra and i == 3:
            con.commit()
        if crash and i == 5:
            os.kill(os.getpid(), signal.SIGKILL)
    con.commit()
    con.close()


def start_worker(*args, crash):
    pid = os.fork()
    if pid == 0:
        try:
            worker(*args, crash)
        except BaseException:
            import traceback
            traceback.print_exc()
            os._exit(1)
        os._exit(0)
    status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if status != (-signal.SIGKILL if crash else 0):
        raise RuntimeError(f"processo terminou com status {status}")


def trial(folder, inputs, passes, expected, extra, crash):
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        db = Path(tmp) / "state.db"
        con = sqlite3.connect(db)
        con.execute("create table blocks(id integer primary key, digest blob)")
        con.close()
        start = clock()
        if crash:
            start_worker(db, inputs, passes, extra, crash=True)
        start_worker(db, inputs, passes, extra, crash=False)
        elapsed = clock() - start
        con = sqlite3.connect(db)
        rows = con.execute("select id, digest from blocks order by id").fetchall()
        con.close()
        if rows != list(enumerate(expected)):
            raise RuntimeError("resultado recuperado divergente")
        return elapsed


def main(folder):
    folder.mkdir(exist_ok=False)
    rng = random.Random(SEED)
    inputs = [rng.randbytes(BLOCK) for _ in range(BLOCKS)]
    loads = [100, 10000, 60000]
    expected = {n: [compute(data, n) for data in inputs] for n in loads}
    with (folder / "runs.csv").open("x", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["round", "iterations", "crash", "extra", "ns_block", "elapsed_ns"])
        for rep in range(9):
            jobs = [(n, crash) for n in loads for crash in (False, True)]
            rng.shuffle(jobs)
            for n, crash in jobs:
                samples = []
                for data in inputs:
                    start = clock()
                    compute(data, n)
                    samples.append(clock() - start)
                cost = round(statistics.median(samples))
                policies = [False, True]
                rng.shuffle(policies)
                for extra in policies:
                    elapsed = trial(folder, inputs, n, expected[n], extra, crash)
                    writer.writerow([rep, n, int(crash), int(extra), cost, elapsed])
                output.flush()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
