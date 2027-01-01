"""Recompute common-window contrasts in integer nanoseconds from raw data."""
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys


def contrasts(path):
    table = {(r['block'],r['cap'],r['fault']):r
             for r in map(json.loads,path.read_text().splitlines()) if r['block']}
    for block in sorted({k[0] for k in table}):
        zero = min(t['ready_ns'] for k,t in table.items() if k[0]==block and k[2])
        index = math.ceil(zero/1_000_000)

        def score(rate,fault):
            batch = table[block,rate,fault]['read_latency_ns'][index:index+1000]
            if len(batch) != 1000:
                raise ValueError('Janela incompleta')
            return sorted(batch)[949]

        for cap in [150,200]:
            raw = score(cap,True) - score(0,True)
            base = score(cap,False) - score(0,False)
            yield dict(block=block,cap=cap,start=index,fault_vs_free_us=raw/1000,
                       control_vs_free_us=base/1000,adjusted_us=(raw-base)/1000)


if __name__=='__main__':
    rows = list(contrasts(Path(sys.argv[1])))
    w = csv.DictWriter(sys.stdout,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    for cap in (150,200):
        for k in ('fault_vs_free_us','adjusted_us'):
            values = [r[k] for r in rows if r['cap']==cap]
            print(cap,k,median(values),sum(t<0 for t in values),file=sys.stderr)
