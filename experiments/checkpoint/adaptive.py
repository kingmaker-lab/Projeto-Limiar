"""Linux checkpoint trial. Example: python3 adaptive.py --mtbf .2 --blocks 128"""
import argparse
import hashlib
import json
import math
import os
import random
import signal
import subprocess
import sys
import tempfile
import time
from collections import deque
from pathlib import Path
from statistics import median

now = time.monotonic


def block(i):
    return hashlib.pbkdf2_hmac("sha256", i.to_bytes(8, "big"), b"checkpoint-v2", 12000)


def persist(folder, name, data):
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, folder / name)
    directory = os.open(folder, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def recover(folder):
    chunks = []
    count = 0
    for p in sorted(folder.glob("chunk-*")):
        start = int(p.name.split("-")[1])
        data = p.read_bytes()
        if start != count or not data or len(data) % 32:
            raise ValueError("invalid checkpoint sequence")
        chunks.append(data)
        count += len(data) // 32
    return count, b"".join(chunks)


def worker(folder, args):
    start, _ = recover(folder)
    end = start
    delta = bytearray()
    costs = deque(maxlen=100)
    before = now()
    persist(folder, "probe", bytes(32))
    costs.append(now() - before)
    last = now()
    child = None
    def reap(blocking):
        nonlocal child
        pid, status = os.waitpid(child, 0 if blocking else os.WNOHANG)
        if pid:
            if status:
                raise RuntimeError("checkpoint writer failed")
            costs.append(float((folder / "cost").read_text()))
            child = None
    while end < args.blocks:
        delta.extend(block(end))
        end += 1
        if child is not None:
            reap(False)
        interval = math.sqrt(2 * median(costs) * args.mtbf)
        p99 = sorted(costs)[math.ceil(.99 * len(costs))-1]
        if (end == args.blocks or child is not None or now()-last < interval
                or args.cutoff-now() < p99):
            continue
        child = os.fork()
        if child == 0:
            try:
                before = now()
                persist(folder, f"chunk-{start:012d}", delta)
                (folder / "cost").write_text(str(now()-before))
            except BaseException:
                os._exit(1)
            os._exit(0)
        start, last = end, now()
        delta.clear()
    if child is not None:
        reap(True)
    if delta:
        persist(folder, f"chunk-{start:012d}", delta)


def trial(args):
    rng = random.Random(args.seed)
    kills = 0
    started = now()
    cutoff = started + args.deadline
    scale = args.mtbf / math.gamma(1 + 1 / args.shape)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        while True:
            command = [sys.executable,__file__,*sys.argv[1:],"--worker",tmp,"--cutoff",str(cutoff)]
            proc = subprocess.Popen(command, start_new_session=True)
            try:
                delay = rng.weibullvariate(scale,args.shape) if kills < args.max_kills else None
                status = proc.wait(timeout=delay)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait()
                kills += 1
                continue
            if status:
                raise RuntimeError(f"worker exited {status}")
            break
        elapsed = now()-started
        count,data = recover(folder)
        if count != args.blocks or data != b"".join(block(i) for i in range(count)):
            raise ValueError("recovery mismatch")
        print(json.dumps({"blocks":count,"kills":kills,"seconds":elapsed,"seed":args.seed,
                          "mtbf":args.mtbf,"shape":args.shape,"max_kills":args.max_kills,
                          "deadline_s":args.deadline,"deadline_met":elapsed<=args.deadline,
                          "chunks":len(list(folder.glob("chunk-*")))}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blocks", type=int, default=128)
    p.add_argument("--mtbf", type=float, default=.2)
    p.add_argument("--shape", type=float, default=1)
    p.add_argument("--deadline", type=float, default=5)
    p.add_argument("--max-kills",type=int,default=3)
    p.add_argument("--seed",type=int,default=301130)
    p.add_argument("--worker",type=Path,help=argparse.SUPPRESS)
    p.add_argument("--cutoff",type=float,default=0,help=argparse.SUPPRESS)
    args=p.parse_args()
    if args.blocks<1 or args.max_kills<0 or any(not math.isfinite(x) or x<=0 for x in (args.mtbf,args.shape,args.deadline)):
        p.error("invalid trial parameters")
    if args.worker:
        worker(args.worker,args)
    else:
        trial(args)
