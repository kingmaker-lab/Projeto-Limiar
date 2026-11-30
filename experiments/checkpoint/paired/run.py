"""Run the registered 480-pair design. Results are resumable at complete-pair boundaries."""
import argparse
import contextlib
import fcntl
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
SIZES = (4096, 65536, 262144, 1048576)
POLICIES = ("fixed_sync", "adaptive_young_cow")
SEED = 30113009
RATE = 15_000_000
PERIOD = 0.01


def load_worker(path):
    os.sched_setaffinity(0, {1})
    piece = random.Random(117).randbytes(int(RATE * PERIOD))
    fd = os.open(path, os.O_RDWR | os.O_DSYNC)
    print("ready", flush=True)
    i = 0
    amount = 0
    import select
    while True:
        started = time.monotonic()
        offset = (i % 32) * len(piece)
        if i % 2 == 0:
            size = os.pwrite(fd, piece, offset)
        else:
            size = len(os.pread(fd, len(piece), offset))
        if size != len(piece):
            raise RuntimeError("short background I/O")
        amount += size
        i += 1
        if select.select([sys.stdin], [], [], max(0, PERIOD-(time.monotonic()-started)))[0]:
            break
    os.close(fd)
    print(amount)


def environment():
    mem = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
    sensors = {}
    for path in Path('/sys/class/thermal').glob('thermal_zone*/temp'):
        try:
            sensors[path.parent.name] = int(path.read_text())
        except OSError:
            pass
    return {"memory_kib": {k:int(mem[k].split()[0]) for k in ('MemAvailable','SwapFree','Dirty','Writeback')},
            "thermal_mC":sensors}


def run_arm(exe, root, policy, calendar, size, load, cooldown):
    time.sleep(cooldown)
    start_env = environment()
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp = Path(tmp)
        bg = None
        if load:
            bg = subprocess.Popen([sys.executable,__file__,"--io",str(root/"warm.bin")],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
            if bg.stdout.readline().strip()!="ready":
                raise RuntimeError("I/O helper failed")
        started = time.monotonic_ns()
        try:
            data = json.loads(subprocess.check_output([exe,policy,str(calendar),str(size),tmp],text=True))
        finally:
            if bg:
                output,_ = bg.communicate("\n",timeout=30)
                if bg.returncode:
                    raise RuntimeError("I/O helper failed")
        elapsed = time.monotonic_ns()-started
        if data["validated"]!=48 or data["computed"]-48!=sum(data["lost"]):
            raise RuntimeError("inconsistent progress accounting")
        data.update(policy=policy,env_start=start_env,env_end=environment(),
                    io_bytes=int(output) if bg else 0, io_window_ns=elapsed)
        return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--cooldown',type=float,default=3)
    args=parser.parse_args()
    out=args.output.resolve()
    out.mkdir(exist_ok=True)
    with (out/'.run-lock').open('a') as lock, tempfile.TemporaryDirectory(dir=out) as temp:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        root=Path(temp)
        exe=root/'bench'
        subprocess.run(['cc','-O2','-std=c17','-Wall','-Wextra','-Werror',HERE/'bench.c','-lm','-o',exe],check=True)
        if not {0,1}<=os.sched_getaffinity(0):
            raise RuntimeError('CPUs 0 and 1 required')
        (root/'warm.bin').write_bytes(random.Random(117).randbytes(32*150000))
        rng=random.Random(SEED)
        cells=list(itertools.product(range(4),SIZES,range(2)))
        design=[]
        for rep in range(15):
            rng.shuffle(cells)
            for cal,size,load in cells:
                order=(rep+cal+SIZES.index(size)+load)%2
                design.append((rep,cal,size,load,order))
        meta={"seed":SEED,"cooldown_s":args.cooldown,"kernel":platform.release(),
              "cpu":next(l.split(':')[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),
              "volume":subprocess.check_output(['findmnt','-n','-o','SOURCE,FSTYPE','-T',out],text=True).strip(),
              "source_sha256":{f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in ('bench.c','run.py')}}
        metadata=out/'environment.json'
        if metadata.exists() and json.loads(metadata.read_text())!=meta:
            raise ValueError("incompatible resumption")
        metadata.write_text(json.dumps(meta,indent=2)+'\n')
        results=out/'pairs.jsonl'
        seen={}
        if results.exists():
            for line in results.read_text().splitlines():
                row=json.loads(line); seen[row["index"]]=row
        with results.open('a',buffering=1) as stream:
            for index,(rep,cal,size,load,order) in enumerate(design):
                if index in seen:continue
                pair=[]
                for policy in (POLICIES[::-1] if order else POLICIES):
                    with (root/'warm.bin').open('rb') as warm:
                        while warm.read(262144): pass
                    pair.append(run_arm(exe,root,policy,cal,size,load,args.cooldown))
                row=dict(index=index,rep=rep,calendar=cal,bytes=size,io=load,runs=pair)
                stream.write(json.dumps(row,separators=(',',':'))+'\n')
                os.fsync(stream.fileno())
                if (index+1)%32==0:
                    print(f"{index+1}/480 pairs",flush=True)


if __name__=='__main__':
    if sys.argv[1:2]==['--io']:
        load_worker(sys.argv[2])
    else:
        main()
