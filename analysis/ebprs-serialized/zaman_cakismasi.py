"""Independent retrospective timing analysis. Reads archived logs only.
Run with Python 3.10+ from project root or pass its path as first argument.
"""
from pathlib import Path
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right
from statistics import mean, stdev
from math import sqrt
import csv, gzip, hashlib, json, sys

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
DEST = ROOT / "sonuclar/hibrit/rakip/hazirlik"          # yalnız çıktı yeri değişti
BASE = ROOT / "sonuclar/hibrit"
PANELS = [('sparse',871),('dense',861),('power',801)]
RULES = [(290,10),(270,100),(290,100),(270,10)]
ARMS = {'sparse':['WSLA99','KAL','KALC'],'dense':['WSLA99','KAL','KALC'],
        'power':['S','S-GUC','KAL','KAL-GUC','KAL-GUC-C']}

def position(points,t):
    i=bisect_right(points,(t,float('inf')))
    if i==0 or i==len(points): return None
    a,x=points[i-1]
    b,y=points[i]
    if b-a>210: return None
    return x+(t-a)*(y-x)/(b-a)

def run(panel,arm,seed):
    if arm in ('KALC','KAL-GUC-C'): sub='cift/seri'
    elif panel!='power': sub='trafik-cesit/seri'
    elif arm=='S': sub='makale1-ek/dcc'
    else: sub='dcc-guc/seri'
    d=BASE/sub/f'{arm}-{seed}'
    f=d/'load.tsv.gz'
    assert hashlib.sha256(f.read_bytes()).hexdigest()==json.loads((d/'completed.json').read_bytes())[f.name]
    pos=defaultdict(list)
    slots=defaultdict(list)
    tx=defaultdict(dict)
    obs=[]
    metadata=Counter(tx=0,other_start=0,plans=0,other_plan=0)
    max_offset=0
    with gzip.open(f,'rb') as stream:
        for line in stream:
            if not line.startswith((b'CBR\t',b'HTX\t',b'AWARE\t',b'LAEV\t')): continue
            v=line.split()
            t=round(float(v[1])*1000)
            n=int(v[2])
            if v[0]==b'CBR':
                pos[n].append((t,float(v[3])))
            elif v[0]==b'HTX':
                c=int(v[3])
                metadata['tx']+=1
                metadata['other_start']+=int(c not in (0,2))
                assert t not in tx[n]
                tx[n][t]=c
                slots[n].append(t)
            elif v[0]==b'AWARE':
                obs.append((t,n,int(v[3])-int(v[4])))
            elif v[3]==b'plan' and int(v[4]):
                delta=int(v[7])-t
                max_offset=max(max_offset,delta)
                metadata['plans']+=1
                metadata['other_plan']+=int(int(v[8]) not in (0,2) or not 1<=delta<=255)
    assert obs
    metadata['max_plan_from_creation_ms']=max_offset
    # All vehicles in a given log use the same 1 ms timebase. A 10/100 ms
    # guard precedes the nominal observation window. Positions are estimates.
    counters={r:Counter() for r in RULES}
    for t,n,miss in obs:
        x=position(pos[n],t)
        near=[]
        if x is not None:
            for j,track in pos.items():
                if j==n: continue
                y=position(track,t)
                if y is not None and abs(y-x)<=290:
                    near.append((j,abs(x-y)))
        for margin in (10,100):
            matched=[]
            other_half=[]
            start=t-1000-margin
            for j,dist in near:
                s=slots[j]
                end=bisect_right(s,t)
                if end==0 or s[end-1]<start or s[end-1] not in tx[n]: continue
                window=s[bisect_left(s,start,0,end):end]
                if all(q in tx[n] for q in window):
                    matched.append(dist)
                    if all(tx[n][q]!=tx[j][q] for q in window):
                        other_half.append(dist)
            for radius in (270,290):
                z=counters[radius,margin]
                hits=sum(q<=radius for q in matched)
                z['samples']+=1
                z['no_position']+=int(x is None)
                z['complete']+=int(miss==0)
                z['blocked']+=int(hits>0)
                z['opposite_only_witness']+=int(any(q<=radius for q in other_half))
                z['overcount']+=int(hits>miss)
                z['contradictions']+=int(hits>0 and miss==0)
    return [dict(panel=panel,arm=arm,seed=seed,radius=r,guard=g,**counters[r,g],**metadata) for r,g in RULES]

def pct(row,field): return 100*row[field]/row['samples']
def group(rows,field): return [pct(r,field) for r in rows]

if __name__=='__main__':
    out=[]
    for panel,first in PANELS:
        for arm in ARMS[panel]:
            for s in range(first,first+5):
                out.extend(run(panel,arm,s))
            sub=[r for r in out if r['panel']==panel and r['arm']==arm]
            print(panel,arm,'blocked / opposite only / complete (%)',*[round(mean(group(sub[::4],key)),3) for key in ('blocked','opposite_only_witness','complete')], 'conflicts',sum(r['contradictions'] for r in sub),'count mismatches',sum(r['overcount'] for r in sub),flush=True)
    with (DEST/'zaman-cakismasi.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=out[0].keys())
        w.writeheader()
        w.writerows(out)
    for panel,first in PANELS:
        for rad,guard in RULES:
            a,b=ARMS[panel][-2:]
            def values(k):return group([r for r in out if (r['panel'],r['arm'],r['radius'],r['guard'])==(panel,k,rad,guard)],'blocked')
            diff=[x-y for x,y in zip(values(a),values(b))]
            half=2.776445*stdev(diff)/sqrt(5)
            print(panel,rad,guard,'blocked decrease, exploratory 95% CI',*[round(f,3) for f in (mean(diff),mean(diff)-half,mean(diff)+half)])
    print('tx, other_start, plans, other_plan',*[sum(r[k] for r in out[::4]) for k in ('tx','other_start','plans','other_plan')], 'max delta',max(r['max_plan_from_creation_ms'] for r in out))
