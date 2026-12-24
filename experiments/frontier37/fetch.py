"""Trace estimates only. All policies share the same calibrated line cost."""
import csv,gzip,sys
from pathlib import Path
K=Path(__file__).resolve().parent
rows=list(csv.DictReader((K/'study.csv').open()))
with gzip.open(next(K.glob('tnd*.gz')),'rt') as f:
 frames=[[(int(a,16),int(b,16)) for a,b in (t.split(':') for t in line.split())]
         for line in f if line[0]!='#' and ':' in line]
assert len(rows)==len(frames)==10 and sum(map(len,frames))==382629
def run(policy,sets=128,ways=1,pf=None,copy=0,early=False,split=False):
    cache=[[] for i in range(sets)]
    for r,frame in zip(rows,frames):
        # Fractional average latency for that frame, rounded only for output.
        cost=int(r['rtl_wait'])/int(r['miss8'])
        now=busy=stall=0
        prev=buf=None
        miss=hits=issued=0
        partial=None
        for pc,op in frame:
            line,k=divmod(pc,8)
            bank=cache[line%sets]
            if line in bank:
                bank.remove(line)
                if partial==line and busy>now:
                    # A word is available two clocks before its successor.
                    delay=max(0,ready[k]-now)
                    stall+=delay
                    now+=delay
            else:
                miss+=1
                delay=max(0,busy-now)
                now+=delay
                stall+=delay
                if line==buf:
                    hits+=1
                    buf=None
                    now+=copy
                    stall+=copy
                elif early:
                    # In-order early restart. Split variant requests suffix first,
                    # then prefix, using a second same-row command if k > 0.
                    first=cost-14
                    if split and k:
                        ready=[now+first+2*(j-k) if j>=k else
                               now+first+2*(7-k)+9+2*j for j in range(8)]
                        busy=max(ready)
                        # Keep this order in a per-offset availability table.
                    else:
                        ready=[now+first+2*j for j in range(8)]
                        busy=ready[7]
                    stall+=ready[k]-now
                    now=ready[k]
                    partial=line
                else:
                    now+=cost
                    stall+=cost
                if len(bank)==ways: bank.pop()
            bank.insert(0,line)
            if pf is not None and prev!=line and now>=busy and line<4095:
                nxt=line+1
                if nxt!=buf and nxt not in cache[nxt%sets]:
                    buf=nxt
                    busy=now+cost
                    issued+=1
            prev=line
            now+=1+(op in (2,4,5,10,0x34,0x35))
        stall+=max(0,busy-now)
        if policy=='F36': assert miss==int(r['miss8']) and round(stall)==int(r['rtl_wait'])
        yield [policy,r['frame'],miss,issued,hits,round(stall),int(r['rtl_wait'])-round(stall)]
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow(['policy','frame','main_misses','prefetches','used','wait_clocks','saving'])
for label,args in [('F36',{}),('2way_1K',dict(sets=64,ways=2)),('2way_2K',dict(ways=2)),
 ('direct_2K',dict(sets=256)),('prefetch_ideal',dict(pf=True)),('prefetch_copy8',dict(pf=True,copy=8)),
 ('restart',dict(early=True)),('suffix_first',dict(early=True,split=True)),
 ('2way_1K_restart',dict(sets=64,ways=2,early=True))]:
    w.writerows(run(label,**args))
# Literal stop: refill from the first missing offset only up to the requested
# word. One prefix length per tag, no lookahead. This charges a new setup
# for each extension and never lets the VM observe a missing word.
prefix=[(-1,0)]*128
for r,frame in zip(rows,frames):
    cost=int(r['rtl_wait'])/int(r['miss8'])
    miss=stall=0
    for pc,op in frame:
        line,k=divmod(pc,8)
        tag,n=prefix[line%128]
        if tag!=line:n=0
        if n<=k:
            miss+=1
            stall+=cost-14+2*(k-n)
            prefix[line%128]=(line,k+1)
    w.writerow(['stop_at_word',r['frame'],miss,0,0,round(stall),int(r['rtl_wait'])-round(stall)])
