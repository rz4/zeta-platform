"""Summarize measured Quartus CSV. Keep refused and timing-failing seeds in counts.
setup and hold are minima across all four corners, ALMs and LABs device totals.
"""
import csv,sys,statistics
from collections import defaultdict
groups=defaultdict(dict)
seeds={3,7,11,19,23,29,41}
for r in csv.DictReader(open(sys.argv[1],newline='')):
    conf=r['config'];seed=int(r['seed'])
    assert seed in seeds and seed not in groups[conf]
    if r['fit']=='refused':groups[conf][seed]=None;continue
    assert r['fit']=='ok' and int(r['corners'])==4
    s,h,a,l,m,d=[float(r[k]) for k in ('setup','hold','alms','labs','m10k','dsp')]
    assert 0<a<=18480 and 0<l<=1848 and 0<m<=308 and 0<d<=66
    groups[conf][seed]=(s>=0 and h>=.050,a,l,m,d)
if 'base' not in groups:raise ValueError('Need a base group')
for name,rows in groups.items():
    passed=[k for k,v in rows.items() if v and v[0]]
    pairs=[(groups['base'][k],v) for k,v in rows.items() if v and groups['base'].get(k)]
    print(name,'passes',sorted(passed),'missing',sorted(seeds-rows.keys()),'matched routed pairs',len(pairs))
    if pairs:
        print('median recovered ALMs, LABs',*[statistics.median(b[i]-a[i] for b,a in pairs) for i in (1,2)])
    if passed:print('least spare LABs on passes',int(1848-max(rows[k][2] for k in passed)))
