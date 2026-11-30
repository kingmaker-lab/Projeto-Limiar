"""Analyze complete pairs. Python 3 standard library; see README for estimand."""
import argparse
import csv
import gzip
import itertools
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape

SIZES = (4096, 65536, 262144, 1048576)
FAILURES = (0, 1, 3, 2)
POLICIES = ("fixed_sync", "adaptive_young_cow")


def quantile(values, p):
    pos = (len(values)-1)*p
    low = math.floor(pos)
    return values[low] + (pos-low)*(values[math.ceil(pos)]-values[low])


def ci(values, seed):
    rng = random.Random(seed)
    distribution = sorted(median(rng.choices(values, k=len(values))) for _ in range(10000))
    return quantile(distribution, .025), quantile(distribution, .975)


def summarize(rows):
    grouped = defaultdict(list)
    indices = set()
    repetitions = set()
    for r in rows:
        key = r['calendar'], r['io'], r['bytes']
        rep = r['rep']
        if r['index'] in indices or (*key, rep) in repetitions:
            raise ValueError('duplicated pair')
        if not 0 <= rep < 15 or r['index'] not in range(480):
            raise ValueError('invalid pair')
        repetitions.add((*key,rep))
        indices.add(r['index'])
        grouped[key].append(r)
    if len(indices)!=480 or set(grouped)!=set(itertools.product(range(4),range(2),SIZES)):
        raise ValueError('incomplete matrix')
    cells=[]
    for (cal,io,size),group in sorted(grouped.items()):
        if len(group)!=15:
            raise ValueError('incomplete cell')
        gains, fg, redo, skip, rates = [], [], [], [], []
        fixed_phi, adapt_phi, async_cost = [], [], []
        order_gain = defaultdict(list)
        for r in group:
            arms = {a['policy']:a for a in r['runs']}
            fixed, adapt = (arms[k] for k in POLICIES)
            for arm in (fixed,adapt):
                if (arm['validated']!=48 or len(arm['lost'])!=FAILURES[cal]
                    or arm['computed']-48!=sum(arm['lost'])):
                    raise ValueError('invalid execution')
                if io:
                    rates.append(arm['io_bytes']*1000/arm['io_window_ns'])
            fixed_phi.append(48e9/fixed['wall_ns'])
            adapt_phi.append(48e9/adapt['wall_ns'])
            gains.append(100*(fixed['wall_ns']/adapt['wall_ns']-1))
            order_gain[r['runs'][0]['policy']].append(gains[-1])
            fg.append((fixed['fg_ns']-adapt['fg_ns'])/1e6)
            redo.append(fixed['computed']-adapt['computed'])
            skip.append(adapt['guard_skips'])
            costs=[ns/count/1e6 for count,ns,bg in adapt['commits'] if bg]
            if costs:
                async_cost.append(median(costs))
        lo,hi=ci(gains,301130+cal*10**7+io*10**6+size)
        wins=sum(g>0 for g in gains)
        nonzero=sum(g!=0 for g in gains)
        sign_p=min(1,2*sum(math.comb(nonzero,j) for j in range(min(wins,nonzero-wins)+1))/2**nonzero)
        cells.append(dict(calendar=cal,io=io,kib=size//1024,n=15,
                          fixed_blocks_s=median(fixed_phi),adaptive_blocks_s=median(adapt_phi),
                          gain_pct=median(gains),ci_low=lo,ci_high=hi,wins=wins,sign_p=sign_p,
                          gain_fixed_first=median(order_gain[POLICIES[0]]),
                          gain_adaptive_first=median(order_gain[POLICIES[1]]),
                          fg_saved_ms=median(fg),blocks_saved=median(redo),guard_skips=sum(skip),
                          bg_ms_block=median(async_cost) if async_cost else None,
                          runs_with_async_commit=len(async_cost),
                          background_MB_s=median(rates) if rates else 0))
    # Familywise sensitivity check on direction; ties are excluded from the sign test.
    previous=0
    for rank,c in enumerate(sorted(cells,key=lambda c:c['sign_p'])):
        previous=max(previous,min(1,(len(cells)-rank)*c['sign_p']))
        c['sign_p_holm']=previous
    return cells


def diagnostics(rows):
    runs = [arm for row in rows for arm in row['runs']]
    def spread(values):
        values = sorted(values)
        return {"min":values[0],"median":median(values),"max":values[-1]} if values else None
    thermal = sorted({k for arm in runs for k in arm['env_start']['thermal_mC']})
    return {
        "pairs":len(rows), "executions":len(runs),
        "validated_blocks":sum(a['validated'] for a in runs),
        "kills":sum(len(a['lost']) for a in runs),
        "guard_skips":sum(a['guard_skips'] for a in runs),
        "fixed_first_pairs":sum(r['runs'][0]['policy']==POLICIES[0] for r in rows),
        "start_thermal_mC":{k:spread(a['env_start']['thermal_mC'][k] for a in runs
                                    if k in a['env_start']['thermal_mC']) for k in thermal},
        "start_memory_kib":{k:spread(a['env_start']['memory_kib'][k] for a in runs)
                            for k in ('Dirty','Writeback','MemAvailable','SwapFree')},
        "io1_observed_MB_s":spread(a['io_bytes']*1000/a['io_window_ns'] for a in runs if a['io_bytes']),
        "wall_seconds":spread(a['wall_ns']/1e9 for a in runs),
        "deadline_misses":sum(a['wall_ns']>5_000_000_000 for a in runs)
    }


def crossings(cells):
    results=[]
    for (cal,io),group in itertools.groupby(cells,key=lambda c:(c['calendar'],c['io'])):
        points=list(group)
        for a,b in itertools.pairwise(points):
            if a['gain_pct']*b['gain_pct']>0:
                continue
            supported=(a['ci_low']>0 and b['ci_high']<0) or (a['ci_high']<0 and b['ci_low']>0)
            dy=b['gain_pct']-a['gain_pct']
            fraction=-a['gain_pct']/dy if dy else None
            x0,x1=a['bg_ms_block'],b['bg_ms_block']
            root_cost=(x0+fraction*(x1-x0) if None not in (x0,x1,fraction) else None)
            root_kib=(a['kib']+fraction*(b['kib']-a['kib']) if fraction is not None else None)
            results.append(dict(calendar=cal,io=io,lower_kib=a['kib'],upper_kib=b['kib'],
                                a_ms_block=a['bg_ms_block'],b_ms_block=b['bg_ms_block'],
                                opposite_intervals=supported,
                                secant_ms_block=root_cost,secant_kib=root_kib))
    return results


def plot(cells,path):
    # Vector plot with one panel per fault calendar. Each marker is labelled by payload (KiB).
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="790" viewBox="0 0 1100 790">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<g font-family="sans-serif" fill="#162839">']
    def label(x,y,s,size=13):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}">{escape(str(s))}</text>')
    def line(x1,y1,x2,y2,color,width=1):
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')
    label(35,34,'Prometheus · ganho de vazão e custo amortizado por bloco',23)
    label(35,60,'Medianas de 15 pares por célula. Barras verticais: IC 95% pontual. Rótulos: tamanho do bloco em KiB.')
    label(35,81,'Azul: sem concorrente. Laranja: com concorrente. Cada calendário usa escala X logarítmica própria.')
    colors=['#146197','#b04f17']
    for cal in range(4):
        left=75+(cal%2)*550; top=135+(cal//2)*325; width=430; height=205
        pts=[c for c in cells if c['calendar']==cal and c['bg_ms_block']]
        if not pts: continue
        low=min(math.log10(c['bg_ms_block']) for c in pts)-.15
        high=max(math.log10(c['bg_ms_block']) for c in pts)+.15
        yl=min(-5,math.floor(min(c['ci_low'] for c in pts)/10)*10)
        yh=max(5,math.ceil(max(c['ci_high'] for c in pts)/10)*10)
        x=lambda val:left+width*(math.log10(val)-low)/(high-low)
        y=lambda val:top+height*(yh-val)/(yh-yl)
        label(left,top-12,f'C{cal} · {FAILURES[cal]} falha(s)',18)
        for tick in sorted({yl,0,yh}):
            line(left,y(tick),left+width,y(tick),'#bbc4c9')
            label(left-44,y(tick)+5,f'{tick}%')
        for frac in (0,.5,1):
            val=10**(low+frac*(high-low))
            label(left+frac*width-16,top+height+22,f'{val:.2f}')
        label(left,top+height+48,'Custo de escrita assíncrona (ms/bloco)')
        for c in pts:
            xx=x(c['bg_ms_block']); yy=y(c['gain_pct']); color=colors[c['io']]
            line(xx,y(c['ci_low']),xx,y(c['ci_high']),color,2)
            for tick in ('ci_low','ci_high'):
                line(xx-3,y(c[tick]),xx+3,y(c[tick]),color)
            parts.append(f'<circle cx="{xx}" cy="{yy}" r="3.5" fill="{color}"/>')
            label(xx+4,yy+(-5 if c['io']==0 else 14),c['kib'],10)
    parts.append('</g></svg>')
    path.write_text('\n'.join(parts)+'\n')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    raw=args.directory/'pairs.jsonl'
    if raw.exists():
        data=raw.read_bytes()
    else:
        data=gzip.decompress((args.directory/'pairs.jsonl.gz').read_bytes())
    rows=[json.loads(line) for line in data.splitlines()]
    cells=summarize(rows)
    (args.directory/'diagnostics.json').write_text(json.dumps(diagnostics(rows),indent=2)+'\n')
    with (args.directory/'cells.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cells[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(cells)
    (args.directory/'crossings.json').write_text(json.dumps(crossings(cells),indent=2)+'\n')
    plot(cells,args.directory/'gain.svg')


if __name__=='__main__':
    main()
