"""Compare two builds against matched physical timing and workload evidence."""
import math,sys,json,csv,statistics
from pathlib import Path
BUDGET=864000
def decimal(x):
    value=float(x)
    if not math.isfinite(value):raise ValueError('nonfinite measurement')
    return value
def readset(path):
    d=Path(path)
    def rows(n):
        with (d/n).open() as f:return list(csv.DictReader(f))
    fits={}
    for r in rows('fits.csv'):
        s=r['seed'].strip()
        if not s or s in fits:raise ValueError('missing or duplicate seed')
        # Minima must include all four corners, even on failing routed fits.
        if r['status']=='no_fit':fits[s]=False;continue
        if r['status']!='routed' or int(r['corners'])!=4:raise ValueError('incomplete fit')
        fits[s]=decimal(r['setup_ns'])>=0 and decimal(r['hold_ns'])>=.050
    if len(fits)<7:raise ValueError('supply at least the seven reference seeds')
    frames={}
    for r in rows('frames.csv'):
        key=(r['workload'],int(r['frame']))
        if not key[0] or key in frames or key[1]<0:raise ValueError('bad workload key')
        if r['saturated']!='0':raise ValueError('censored clock sample requires follow-up')
        t=int(r['clocks'])
        if t<=0:raise ValueError('nonpositive frame time')
        frames[key]=t
    if not frames:raise ValueError('empty replay')
    checks=json.loads((d/'checks.json').read_text())
    for k in ['source','protocol','inputs']:
        if not isinstance(checks[k],str) or not checks[k].strip():raise ValueError('missing '+k)
    if checks['source'] not in ('pocket','rtl'):raise ValueError('need pocket or rtl')
    expected={('TND',i) for end in (699,10499,12299,15899,17999,20799,21199,21999)
              for i in range(end-99,end+1)}
    if not expected.issubset(frames):raise ValueError('missing TND frames')
    return fits,frames,checks
def assess(a,b):
    fa,ta,ca=a;fb,tb,cb=b
    if fa.keys()!=fb.keys() or ta.keys()!=tb.keys():raise ValueError('unpaired seeds or frames')
    for k in ['source','protocol','inputs']:
        if ca[k]!=cb[k]:raise ValueError('mismatched '+k)
    reasons=[]
    for evidence in (ca,cb):
        for k in ('law','cross','recordings','aligned','same_instruction_counts','no_input_delay','cold_boot','legacy_audio','save_restore'):
            if evidence.get(k) is not True:reasons.append('unverified '+k)
    if ca['source']!='rtl':reasons.append('use integrated RTL for the timed windows')
    for k in ('rgb','audio','seals','dmem','overflow','pocket_boot','pocket_replay','sleep_dock'):
        if cb.get(k) is not True:reasons.append('candidate unverified '+k)
    if max(tb.values())>BUDGET:reasons.append('deadline miss')
    if sum(fb.values())<max(6,sum(fa.values())):reasons.append('fewer timing passes or no usable build')
    def stats(ts):
        v=sorted(ts)
        return dict(n=len(v),late=sum(t>BUDGET for t in v),peak=v[-1],p99=v[math.ceil(.99*len(v))-1],mean=round(statistics.mean(v),3))
    out={};improved=False
    for w in sorted(set(key[0] for key in ta)):
        keys=[k for k in ta if k[0]==w]
        x,y=[stats(t[k] for k in keys) for t in (ta,tb)]
        new=sum(ta[k]<=BUDGET<tb[k] for k in keys)
        if new:reasons.append(w+' new deadline misses')
        for field in ('late','peak','p99','mean'):
            if y[field]>x[field]:reasons.append(w+' worse '+field)
            if y[field]<x[field]:improved=True
        out[w]=dict(reference=x,candidate=y,new_misses=new)
    if not improved and sum(fb.values())==sum(fa.values()):reasons.append('no measured speed or fit gain')
    return dict(decision='hold' if reasons else 'eligible for freeze review',source=ca['source'],
                reasons=sorted(set(reasons)),timing_passes=[sum(fa.values()),sum(fb.values())],workloads=out)
if __name__=='__main__':
    result=assess(readset(sys.argv[1]),readset(sys.argv[2]))
    print(json.dumps(result,indent=2));sys.exit(int(result['decision']=='hold'))
