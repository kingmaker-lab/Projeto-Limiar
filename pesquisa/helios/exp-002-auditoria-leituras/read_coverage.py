"""Read denominators and two separate latency distributions; no imputing missing times."""
import json, math, sys
from collections import Counter
from pathlib import Path
STEP_NS = 1_000_000
STATES = ('completed', 'timeout', 'error', 'unsent', 'pending', 'unknown')

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def p95(values):
    return sorted(values)[math.ceil(.95*len(values))-1] / 1000 if values else None

def summarize(trace, expected):
    # Trace must enumerate all scheduled slots, including non-completions.
    require(len(trace)==expected, 'missing scheduled slots')
    counts = Counter({k:0 for k in STATES})
    queue_and_service, service = [], []
    for i, (identifier, scheduled, dispatch, completed, state) in enumerate(trace):
        require(identifier==i and scheduled==i*STEP_NS, 'schedule or ID mismatch')
        require(state in STATES, 'unknown terminal classification')
        if dispatch is not None:
            require(dispatch>=scheduled, 'dispatch before schedule')
        if completed is not None:
            require(dispatch is not None and completed>=dispatch, 'completion before dispatch')
        if state=='completed':
            require(dispatch is not None and completed is not None,'missing timestamp')
            queue_and_service.append(completed-scheduled)
            service.append(completed-dispatch)
        elif state=='unsent':
            require(dispatch is None and completed is None,'unsent with timestamps')
        counts[state]+=1
    result=dict(scheduled=expected, **counts)
    result.update(agenda_to_completion_p95_us=p95(queue_and_service),
                  dispatch_to_completion_p95_us=p95(service),
                  p95_denominator=counts['completed'],
                  complete_coverage=(counts['completed']==expected),
                  coverage_gate_passed=(counts['completed']==expected and expected>=100))
    return result

def audit(folder):
    meta=json.loads((folder/'meta.json').read_text())
    rows=[json.loads(line) for line in (folder/'raw.jsonl').read_text().splitlines()]
    n=meta['seconds']*1000
    require(len(rows)==len(meta['schedule']), 'incomplete campaign')
    result=[]
    for pos, r in enumerate(rows):
        require(r['index']==pos, 'trial order')
        require(r['status']=='ok','incomplete trial; no timing conclusion')
        trace=r['read_trace']
        a=summarize(trace,n)
        require([t[3]-t[1] for t in trace]==r['read_latency_ns'],'legacy latency mismatch')
        require(a['complete_coverage'], 'read not completed')
        result.append(dict(index=pos,block=r['block'],cap=r['cap'],fault=r['fault'],protected=r['protected'],**a))
    return result

if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
