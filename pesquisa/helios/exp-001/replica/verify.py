"""Run from exp-001. Retain all observations, flag out-of-window runs."""
import json,math,pathlib,statistics,subprocess,sys
from heapq import nsmallest
if not __debug__: raise SystemExit('Disable -O')
def p95(row,a,z):
    v=[t*1000-i for i,t in enumerate(row['reads']) if a<=i/1000<z]
    assert len(v)>=100 and min(v)>=0
    return nsmallest(math.ceil(.95*len(v)),v)[-1]
for src in sys.argv[1:] or ['final.jsonl','replica/repeat.jsonl','replica/second/repeat.jsonl']:
    rows=list(map(json.loads,open(src)))
    data={(r['block'],r['protected'],r['fault']):r for r in rows}
    assert len(rows)==len(data)==16
    for (b,d,f),r in data.items():
        assert len(r['reads'])==2000 and len(r['arrivals'])==len(r['acks'])==200
        assert not (r['missing'] or r['unexpected'])
        assert r['extra']==([61] if f and not d else [])
        assert all(a<=k for a,k in zip(r['arrivals'],r['acks'],strict=True))
        if f: assert .6<=r['cut']<r['restart']<r['ready']<r['empty']
    print(src,'integrity OK')
    bad=[(r['block'],int(r['protected']),r['empty']) for r in rows if r['fault'] and r['empty']>=1.99]
    print('outside (block,protection,empty_s)',bad)
    if not bad:
        out=subprocess.check_output([sys.executable,'-B','analyze.py',src])
        if src=='final.jsonl':assert out==pathlib.Path('summary.txt').read_bytes()
    for d in [0,1]:
        for phase in ['cut','ready']:
            dt=[];delta=[]
            for b in range(1,5):
                r=data[b,d,1];a,z=r[phase],r['empty']
                dt.append(1000*(z-a))
                if z<1.99:delta.append(p95(r,a,z)-p95(data[b,d,0],a,z))
            for k,values in [('ms',dt),('delta ms',delta)]:
                if not values:continue
                name='total' if phase=='cut' else 'drain'
                line=f'{d} {name} {k} {round(statistics.median(values),4)} {[round(x,4) for x in values]}'
                if not bad:assert line in out.decode().splitlines()
                print(line)
    cpu=[data[b,1,0]['cpu_ms']-data[b,0,0]['cpu_ms'] for b in range(1,5)]
    print('paired CPU ms',statistics.median(cpu),cpu)
