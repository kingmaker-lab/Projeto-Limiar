"""Collect matched quartets on N4020 or rebuild the C17 binary."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'paired'
sys.path.insert(0,str(BASE))
from run import run_arm

ARMS = ('fixed_sync','fixed_async','adaptive_sync','adaptive_async')
ORDERS = ((0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1))
CELLS = [(1,k) for k in (4,64,128,160,192,256,1024)] + [(0,4),(2,256)]
REPS = 16
SEED = 12012026


def build(folder):
    source=BASE/'bench.c'
    if hashlib.sha256(source.read_bytes()).hexdigest()!='81a488487a3d82ea1b03b6d22b2bfc0ed289ad731c45c820c4d1213292e90c54':
        raise ValueError('historical C source changed')
    target=folder/'bench.c'
    target.write_bytes(source.read_bytes())
    subprocess.run(['patch','-s',target,HERE/'bench.patch'],check=True)
    exe=folder/'bench'
    subprocess.run(['cc','-O2','-std=c17','-Wall','-Wextra','-Werror',target,'-lm','-o',exe],check=True)
    return exe


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    root=args.output.resolve()
    root.mkdir(exist_ok=False)
    package=next(p.parent.name for p in Path('/sys/class/thermal').glob('thermal_zone*/type')
                 if p.read_text().strip()=='x86_pkg_temp')
    rng=random.Random(SEED)
    with tempfile.TemporaryDirectory(dir=root) as tmp, gzip.open(root/'quartets.jsonl.gz','wt') as stream:
        tmp=Path(tmp)
        exe=build(tmp)
        for rep in range(REPS):
            cells=CELLS.copy()
            rng.shuffle(cells)
            for cal,kib in cells:
                order=ORDERS[(rep+CELLS.index((cal,kib)))%4]
                runs=[]
                for idx in order:
                    arm=run_arm(exe,tmp,ARMS[idx],cal,kib*1024,0,1.5)
                    arm['package_start_mC']=arm['env_start']['thermal_mC'][package]
                    if len(arm['lost'])!=(0,1,3)[cal]:
                        raise ValueError('missing interruption')
                    runs.append(arm)
                stream.write(json.dumps(dict(rep=rep,calendar=cal,kib=kib,runs=runs),separators=(',',':'))+'\n')
                stream.flush()
            print(f'{rep+1}/{REPS} rounds',flush=True)


if __name__=='__main__':
    main()
