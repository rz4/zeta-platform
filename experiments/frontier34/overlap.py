"""Read one continuous simulator stderr trace per invocation. Never pair across reset."""
import sys,csv,statistics
from pathlib import Path
def read(path):
    events=[]
    with open(path) as f:
        for line in f:
            if line.startswith('@ '):
                _,t,op,a=line.split()
                events.append((int(t),op,int(a)))
            elif line.startswith('CLK '):
                meta={}
                for t,op,a in events:
                    if op in ('VM','END','GPU','TAIL','FIN'):
                        if op in meta:raise ValueError('duplicate phase '+op)
                        meta[op]=t
                ts=[meta[k] for k in ('VM','END','GPU','TAIL','FIN')]
                assert ts==sorted(ts)
                yield dict(events=events,clk=int(line.split()[1]),**meta)
                events=[]
    if events:raise ValueError('missing CLK meter or truncated frame')
def pair(p,n,idx,mode,private):
    # Conservatively protect the whole observed set, even idle B addresses.
    reads=set(); writes=set()
    for t,op,a in p['events']:
        if t>=p['GPU']:
            if op=='BR':reads.add(a)
            if op=='BW':writes.add(a)
    vm=n['END']-n['VM']; paint=p['TAIL']-p['GPU']
    allowed=min(vm,paint)
    why='vm-end' if vm<=paint else 'paint-end';addr=''
    for t,op,a in n['events']:
        dt=t-n['VM']
        if not 0<=dt<allowed:continue
        if op in ('FAR','MISS'):why=op
        elif op in ('R','W') and a in writes:why='feedback-'+op
        elif op=='W' and a in reads:why='previous-read'
        elif op=='W' and mode=='private' and not private[0]<=a<private[1]:why='outside-private'
        elif op=='W' and mode=='readonly':why='first-write'
        else:continue
        addr=a;allowed=dt;break
    # Cost between consecutive paint launches including the actual serialized tail.
    serial=(p['FIN']+1-p['GPU'])+(n['clk']-(n['FIN']+1-n['GPU']))
    return [idx,mode,serial,paint,vm,allowed,min(vm,paint)-allowed,serial-allowed,why,addr]
def main():
    path=Path(sys.argv[1]);private=tuple(map(int,sys.argv[2:4])) or (0,0)
    assert len(private)==2 and 0<=private[0]<=private[1]<=16384
    prev=None;rows=[]
    for i,n in enumerate(read(path)):
        if prev is not None:
            for mode in ('readonly','private','observed'):
                rows.append(pair(prev,n,i,mode,private))
        prev=n
    if not rows:raise ValueError('at least two frames required')
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('pair policy serial paint vm hidden lost projected barrier address'.split())
    out.writerows(rows)
    for mode in ('readonly','private','observed'):
        r=[x for x in rows if x[1]==mode]
        times=sorted(x[7] for x in r)
        print(mode,len(r),'mean serial, vm, hidden, projected',*[round(statistics.mean(x[j] for x in r),2) for j in [2,4,5,7]],'p95',times[(len(r)*95-1)//100],'max',max(times),'misses',sum(t>864000 for t in times),file=sys.stderr)
if __name__=='__main__':main()
