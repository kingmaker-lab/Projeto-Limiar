"""Summarize within-quartet contrasts; positive values indicate time saved."""
import csv
import gzip
import json
import math
from pathlib import Path
import random
from statistics import median, correlation
import sys
from collections import Counter
from collect import ARMS, CELLS, ORDERS, REPS, SEED


def quantile(sorted_values,p):
    pos=(len(sorted_values)-1)*p
    i=math.floor(pos)
    return sorted_values[i]+(pos-i)*(sorted_values[math.ceil(pos)]-sorted_values[i])


def table(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def ranks(values):
    ordered=sorted(values)
    rank={}
    for i,val in enumerate(ordered):
        if val not in rank:
            rank[val]=i+(ordered.count(val)-1)/2
    return [rank[val] for val in values]


def summarize(folder):
    with gzip.open(folder/'quartets.jsonl.gz','rt') as stream:
        data=[json.loads(line) for line in stream]
    observed=Counter((r['calendar'],r['kib'],r['rep']) for r in data)
    if observed!=Counter((cal,kib,rep) for cal,kib in CELLS for rep in range(REPS)):
        raise ValueError('incomplete or duplicate quartets')
    contrasts=[]
    arms=[]
    associations=[]
    diagnostics=[]
    for cell,(cal,kib) in enumerate(CELLS):
        records=sorted((r for r in data if (r['calendar'],r['kib'])==(cal,kib)), key=lambda r:r['rep'])
        rows=[]
        for r in records:
            order=ORDERS[(cell+r['rep'])%4]
            if tuple(a['policy'] for a in r['runs'])!=tuple(ARMS[i] for i in order):
                raise ValueError('unexpected treatment order')
            by_policy={a['policy']:a for a in r['runs']}
            for pos,a in enumerate(r['runs']):
                if (a['validated']!=48 or len(a['lost'])!=(0,1,3)[cal] or
                    a['computed']-48!=sum(a['lost']) or min(a['minor'],a['major'])<0):
                    raise ValueError('invalid execution')
                diagnostics.append(dict(rep=r['rep'],calendar=cal,kib=kib,position=pos+1,
                    policy=a['policy'],package_start_mC=a['package_start_mC'],
                    minor=a['minor'],major=a['major'],forks=a['forks'],
                    wall_ns=a['wall_ns'],recomputed=sum(a['lost'])))
            rows.append(by_policy)
        samples=[]
        for quartet in rows:
            fs,fa,ss,aa=[quartet[p]['wall_ns']/1e6 for p in ARMS]
            samples.append((fs-fa,ss-aa,fs-ss,fa-aa,fa+ss-fs-aa,fs-aa))
        # Common resampling indices retain the joint structure of the estimates.
        rng=random.Random(SEED+cell)
        columns=list(zip(*samples))
        draws=[[] for _ in columns]
        for _ in range(10000):
            idx=rng.choices(range(REPS),k=REPS)
            for column,out in zip(columns,draws):
                out.append(median(column[i] for i in idx))
        for label,values,dist in zip(('fork_fixed','fork_adaptive','agenda_sync','agenda_async','interaction','combined'),columns,draws):
            dist.sort()
            contrasts.append(dict(calendar=cal,kib=kib,effect=label,median_ms=median(values),
                lo95_ms=quantile(dist,.025),hi95_ms=quantile(dist,.975),positive=sum(x>0 for x in values)))
        for sync,writer in ((ARMS[0],ARMS[1]),(ARMS[2],ARMS[3])):
            active=[r for r in rows if r[writer]['forks']>0]
            faults=[r[writer]['minor'] for r in active]
            savings=[r[sync]['wall_ns']-r[writer]['wall_ns'] for r in active]
            rho=(correlation(ranks(faults),ranks(savings))
                 if len(set(faults))>1 and len(set(savings))>1 else None)
            associations.append(dict(calendar=cal,kib=kib,writer=writer,
                runs_with_fork=len(active),spearman_minor_vs_time_saved=round(rho,6) if rho is not None else None))
        for p in ARMS:
            group=[r[p] for r in rows]
            arms.append(dict(calendar=cal,kib=kib,policy=p,wall_ms=median(a['wall_ns']/1e6 for a in group),
                forks=sum(a['forks'] for a in group),runs_with_fork=sum(a['forks']>0 for a in group),
                median_recomputed=median(sum(a['lost']) for a in group),
                minor_per_run=median(a['minor'] for a in group),major_total=sum(a['major'] for a in group)))
    table(folder/'contrasts.csv',contrasts)
    table(folder/'arms.csv',arms)
    table(folder/'faults.csv',associations)
    (folder/'diagnostics.json').write_text(json.dumps(diagnostics,separators=(',',':'))+'\n')


if __name__=='__main__':
    summarize(Path(sys.argv[1]))
