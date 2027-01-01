"""Auditable validation, paired estimates, and explicit censoring. Python 3.9+."""
import bisect
import collections
import csv
import json
import math
from pathlib import Path
import statistics
import sys

from run import design
from trial import check, MS, SEC, STEP, GAP, TARGET

CAPS = (0, 150, 200)


def nondecreasing(values):
    return all(a <= b for a,b in zip(values, values[1:]))


def valid(r, seconds, mode):
    fault = r['fault']
    n = seconds * 100
    ids = list(range(1,n+1))
    sent = r['sent']
    ack = r['ack']
    at = r['arrival_ns']
    latency = r['read_latency_ns']
    check(r['status'] == 'ok' and r['returncode'] == 0, 'exit')
    check(len(at)==n and all(t>=i*STEP for i,t in enumerate(at)) and nondecreasing(at), 'producer')
    check(len(latency)==10*n and min(latency)>=0 and
          nondecreasing([i*MS+t for i,t in enumerate(latency)]), 'reads')
    attempts = ids[:TARGET] + ([TARGET] if fault else []) + ids[TARGET:]
    check([i for t,i in sent] == attempts, 'dispatch IDs')
    check([i for t,i,w in ack] == ids, 'ACK IDs')
    check(all(t>=at[i-1] for t,i in sent), 'early dispatch')
    check(nondecreasing([t for t,_ in sent]), 'unsorted dispatches')
    check(nondecreasing([t for t,_,_ in ack]), 'unsorted ACKs')
    for t,i,w in ack:
        index = i - 1 + int(fault and i>=TARGET)
        check(t>=sent[index][0] and (index+1==len(sent) or t<=sent[index+1][0]), 'FIFO timestamp')
        check(w==int(not (i==TARGET and fault and r['protected'])), 'write count')
    check(not r['missing'] and not r['unexpected'], 'missing or unexpected')
    expected = [TARGET] if fault and not r['protected'] else []
    check(r['extra']==expected and r['effects']==n+len(expected), 'duplicates')
    check(sum(w for t,i,w in ack)+(r['cut_writes'] or 0)==r['effects'], 'effect audit')
    check(min(r['cpu_ms'])>0 and min(r['rss_kib'])>0 and sum(r['file_bytes'].values())>0, 'resources')
    if mode == 'n4020':
        check(r['idle_fraction']>=.8 and max(max(t.values()) for t in r['preflight'])<=79,
              'preflight')
        check(max(max(t.values()) for _,t in r['thermal'])<85, 'temperature')
    if not fault:
        check(all(r[k] is None for k in ('cut_ns','restart_ns','ready_ns','empty_ns',
                                          'exitcode','cut_writes','q_ready','q_restart')), 'control')
        return
    cut, restart, ready, empty = (r[k+'_ns'] for k in ('cut','restart','ready','empty'))
    check(r['exitcode']==71 and r['cut_writes']==1 and
          sent[TARGET-1][0]<=cut and cut+GAP<=restart<ready<=sent[TARGET][0]<empty,
          'interruption')
    check(any(cut<t<restart for t in at), 'no arrivals while down')
    check(any(cut<i*MS+t<restart for i,t in enumerate(latency)), 'no reads while down')
    for t,field in [(restart,'q_restart'),(ready,'q_ready')]:
        check(r[field] == bisect.bisect_right(at,t)-(TARGET-1), field)
    drained = next(t for t,i,w in ack if i>=TARGET and (i==n or t<i*STEP))
    check(drained == empty, 'not first drain')
    if r['cap']:
        times = [t for t,i in sent if ready<=t<empty]
        check(all((b-a)*r['cap']>=SEC for a,b in zip(times,times[1:])), 'rate exceeded')


def p95(r, lo, hi):
    values = r['read_latency_ns'][lo:hi]
    check(0<=lo<hi<=len(r['read_latency_ns']) and len(values)>=100, 'p95 interval')
    return sorted(values)[math.ceil(.95*len(values))-1]/MS


def ceilms(t):
    return (t+MS-1)//MS


def window(a,b,lo,hi):
    if hi-lo<100 or hi > len(a['read_latency_ns']):
        return None,None,None
    base,fail = p95(a,lo,hi), p95(b,lo,hi)
    return base,fail,fail-base


def pair(base,fault,common_start):
    r = fault
    ready = r['ready_ns']
    empty = r['empty_ns']
    cutoff = (len(r['arrival_ns'])-1)*STEP
    stop = min(empty,cutoff)
    censored = empty >= cutoff
    count = sum(ready<=t<cutoff and t<=empty for t,i,w in r['ack'])
    dt = max(0,stop-ready)
    lo,hi = ceilms(ready),ceilms(stop)
    same = window(base,r,common_start,common_start+1000)
    drain = window(base,r,lo,hi) if not censored else (None,None,None)
    return dict(block=r['block'],cap=r['cap'],censored=censored,
                backlog_restart=r['q_restart'],backlog_ready=r['q_ready'],
                cut_ready_ms=(ready-r['cut_ns'])/MS,
                drain_ms=dt/MS if not censored else None,
                observed_under_load_ms=dt/MS,total_ms=(empty-r['cut_ns'])/MS if not censored else None,
                empty_from_start_ms=empty/MS,
                ack_count=count,ack_per_s=count*SEC/dt if dt>0 else None,
                arrivals_during=sum(ready<=t<cutoff and t<=empty for t in r['arrival_ns']),
                drain_n=max(0,hi-lo),p95_control_ms=drain[0],p95_failure_ms=drain[1],
                delta_p95_ms=drain[2],common_first_index=common_start,
                fixed_base_ms=same[0],fixed_fault_ms=same[1],fixed_delta_ms=same[2],
                cpu_ms=sum(r['cpu_ms']),cpu_delta_ms=sum(r['cpu_ms'])-sum(base['cpu_ms']),
                producer_peak_kib=r['rss_kib'][0],child_peak_kib=r['rss_kib'][1],
                live_bytes=sum(r['file_bytes'].values()),closed_bytes=r['final_db_bytes'],
                peak_c=max((max(s.values()) for _,s in r['thermal']),default=None))


def median(seq):
    vals = [v for v in seq if v is not None]
    return round(statistics.median(vals),6) if vals else None


def summarize(pairs):
    out = []
    for cap in CAPS:
        rows = [r for r in pairs if r['cap']==cap]
        refs = {r['block']:r for r in pairs if r['cap']==0}
        def contrasts(key):
            return [r[key]-refs[r['block']][key] for r in rows
                    if None not in (r[key],refs[r['block']][key])]
        delta = contrasts('fixed_delta_ms')
        times = contrasts('drain_ms')
        out.append(dict(cap=cap,blocks=len(rows),censored=sum(r['censored'] for r in rows),
                        n_p95_drain=sum(r['delta_p95_ms'] is not None for r in rows),
                        n_fixed=len(delta),n_drain_diff=len(times),
                        fixed_vs_free_ms=median(delta),drain_vs_free_ms=median(times),
                        improved_vs_free=sum(x<0 for x in delta),
                        fixed_vs_free_by_block=[round(x,6) for x in delta],
                        medians={k:median(r[k] for r in rows) for k in rows[0]
                                 if k not in ('cap','block','censored')}))
    return out


def analyze(folder):
    meta = json.loads((folder/'meta.json').read_text())
    plan = list(design(meta['seed'],meta['blocks']))
    raw = list(map(json.loads,(folder/'raw.jsonl').read_text().splitlines()))
    check(len(plan)==len(raw) and meta['schedule']==plan,'incomplete campaign')
    by_key = {}
    for k,(r,arm) in enumerate(zip(raw,plan)):
        check(r['index']==k and all(r[i]==v for i,v in arm.items()), 'order')
        valid(r,meta['seconds'],meta['mode'])
        by_key[r['block'],r['cap'],r['fault']] = r
    pairs = []
    for b in range(1,meta['blocks']+1):
        # Same 1,000 scheduled queries in all six arms, including fast recoveries.
        origin = ceilms(min(by_key[b,c,True]['ready_ns'] for c in CAPS))
        for cap in CAPS:
            pairs.append(pair(by_key[b,cap,False],by_key[b,cap,True],origin))
    audit = dict(mode=meta['mode'],blocks=meta['blocks'],protected_trials=len(raw)-1,
                 protected_events=sum(len(r['ack']) for r in raw if r['protected']),
                 protected_reads=sum(len(r['read_latency_ns']) for r in raw if r['protected']),
                 protected_retries=sum(len(r['sent'])-len(r['ack']) for r in raw if r['protected']),
                 missing=sum(len(r['missing']) for r in raw),
                 unexpected=sum(len(r['unexpected']) for r in raw),
                 excess_protected=sum(len(r['extra']) for r in raw if r['protected']),
                 positive_extra=raw[0]['extra'],policies=summarize(pairs))
    return pairs,audit


def output(folder,destination):
    pairs,audit = analyze(folder)
    with (destination/'pairs.csv').open('x',newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=pairs[0].keys(),lineterminator='\n')
        w.writeheader()
        for row in pairs:
            w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})
    with (destination/'summary.json').open('x') as stream:
        print(json.dumps(audit,indent=2),file=stream)
    return audit


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    res = output(folder,Path(sys.argv[2]) if len(sys.argv)>2 else folder)
    print('OK',res['protected_trials'],res['protected_retries'],res['positive_extra'])
