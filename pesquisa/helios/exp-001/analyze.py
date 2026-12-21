import json, math, statistics, sys
from collections import defaultdict

def p95(row,a,b):
    data=sorted(t*1000-i for i,t in enumerate(row['reads']) if a<=i/1000<b)
    assert len(data)>=100 and min(data)>=0
    return data[math.ceil(.95*len(data))-1]

table={}
for line in open(sys.argv[1]):
    r=json.loads(line)
    key=r['block'],r['protected'],r['fault']
    assert key not in table
    table[key]=r
    assert len(r['reads'])==2000 and len(r['arrivals'])==len(r['acks'])==200
    assert not r['missing'] and not r['unexpected']
    assert r['extra']==([61] if r['fault'] and not r['protected'] else [])
assert len(table)==16
values=defaultdict(list)
for b in range(1,5):
    for d in (0,1):
        normal,fail=(table[b,d,f] for f in (0,1))
        a,start,ready,end=(fail[k] for k in ('cut','restart','ready','empty'))
        assert .6<=a<start<ready<end<1.99
        assert any(a<t<start for t in fail['arrivals'])
        assert any(a<t<start for t in fail['reads'])
        for phase,x,y in [('total',a,end),('restart',start,end),('drain',ready,end)]:
            base,actual=[p95(row,x,y) for row in (normal,fail)]
            values[d,phase+' ms'].append((y-x)*1000)
            values[d,phase+' control p95'].append(base)
            values[d,phase+' fault p95'].append(actual)
            values[d,phase+' delta ms'].append(actual-base)
        values[d,'queue'].append(fail['backlog'])
        for f,row in enumerate([normal,fail]):
            for k in ('cpu_ms','producer_kib','consumer_kib'):
                values[d,str(f)+' '+k].append(row[k])
for k in ('cpu_ms','producer_kib','consumer_kib'):
    values['paired',k]=[table[b,1,0][k]-table[b,0,0][k] for b in range(1,5)]
for k,v in values.items():
    print(*k,round(statistics.median(v),4),[round(x,4) for x in v])
