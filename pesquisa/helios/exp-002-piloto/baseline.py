"""Secondary descriptive analysis. Accepts the unmodified EXP-001 folder."""
import csv
import json
import math
from pathlib import Path
import statistics
import sys
from bisect import bisect_right

from trial import check


def old_p95(row,lo,hi):
    values = [1000*row['reads'][i]-i for i in range(lo,hi)]
    check(len(values)>=100 and min(values)>=0,'window')
    return sorted(values)[math.ceil(len(values)*.95)-1]


def groups(root):
    for group,f in enumerate(['final.jsonl','replica/repeat.jsonl','replica/second/repeat.jsonl']):
        table = {(r['block'],r['protected'],r['fault']):r
                 for r in map(json.loads,(root/f).read_text().splitlines())}
        check(len(table)==16,'dimensions')
        for (b,p,fault),r in table.items():
            check(len(r['reads'])==2000 and len(r['acks'])==len(r['arrivals'])==200,'observations')
            check(not r['missing'] and not r['unexpected'] and
                  r['extra']==([61] if fault and not p else []),'effects')
        for b in range(1,5):
            base,r = table[b,True,False],table[b,True,True]
            ready,end = r['ready'],r['empty']
            q = bisect_right(r['arrivals'],ready)-bisect_right(r['acks'],ready)
            lo,hi = math.ceil(ready*1000),math.ceil(end*1000)
            paired = None if end>=1.99 else old_p95(r,lo,hi)-old_p95(base,lo,hi)
            yield dict(campaign=group,block=b,q_restart=r['backlog'],q_ready=q,
                       cut_ms=r['cut']*1000,cut_ready_ms=(ready-r['cut'])*1000,
                       empty_ms=end*1000,observed_drain_ms=(end-ready)*1000,
                       censored=end>=1.99,delta_p95_ms=paired)


if __name__=='__main__':
    rows = list(groups(Path(sys.argv[1])))
    w=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader()
    for row in rows:
        w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})
