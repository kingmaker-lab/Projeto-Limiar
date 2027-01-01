"""Post hoc optimistic drain limits. No attempt to predict N4020 latencies."""
import csv
import json
import sys
from pathlib import Path

from trial import SEC, STEP, TARGET, MS, check


def floor_ns(ready,cap,n):
    """Earliest possible drain under scheduled arrivals, starting at ID 61.
    Dispatch immediately when ready. No ACK cost. Integer ns like trial.py.
    Once an earlier dispatch empties the queue we never consider later slots.
    """
    gap = (SEC+cap-1)//cap if cap else 0
    for i in range(TARGET,n+1):
        t = ready + (i-TARGET)*gap
        if t >= (n-1)*STEP:
            return None
        if t < i*STEP:
            return t-ready
    return None


def historical(path):
    for row in csv.DictReader(path.open()):
        ready = round((float(row['cut_ready_ms'])+float(row['cut_ms']))*MS)
        for rate in [150,200]:
            t = floor_ns(ready,rate,200)
            yield dict(campaign=row['campaign'], block=row['block'],cap=rate,
                       ready_ms=ready/MS,remaining_ms=(199*STEP-ready)/MS,
                       impossible_in_original_window=t is None,
                       minimum_ms=None if t is None else t/MS)


def verify_new(path):
    for r in map(json.loads,path.read_text().splitlines()):
        if not (r['cap'] and r['fault'] and r['status']=='ok'):
            continue
        n = len(r['arrival_ns'])
        t = floor_ns(r['ready_ns'],r['cap'],n)
        if r['empty_ns'] < (n-1)*STEP:
            check(t is not None and t<=r['empty_ns']-r['ready_ns'],'inconsistent drain')


if __name__ == '__main__':
    rows = list(historical(Path(sys.argv[1])))
    for raw in sys.argv[2:]:
        verify_new(Path(raw))
    w = csv.DictWriter(sys.stdout,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
