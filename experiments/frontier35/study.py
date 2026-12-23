"""Offline upper bounds on skip opportunities. Stream from probe.py."""
from collections import Counter
from pathlib import Path
import sys
def analyze(path):
    c=Counter()
    def reset():
        nonlocal seen,cache,run,block,last
        seen=set(); cache={};run=[];block=[];last=None
    seen=cache=run=block=last=None
    reset()
    for line in open(path):
        t=line.split()
        if not t:continue
        if t[0]=='CLK':c['frames']+=1
        if t[0]=='B35':reset();c['bands']+=1
        if t[0]=='W35':
            time,a,z=map(int,t[1:])
            i=a//8
            cache.pop(i,None) # invalidate even a single partial write
            if a%8==0:run=[]
            if len(run)==a%8 and (not run or run[-1][0]==a-1):
                run.append((a,z))
                if len(run)==8:cache[i]=(time,max(v for _,v in run))
            else:run=[]
        if t[0]!='P35':continue
        time,tri,a,z,old,fast=map(int,t[1:])
        assert 0<=a<10240
        c['samples']+=1;c['again']+=a in seen;seen.add(a)
        c['hidden']+=z>old;c['ties']+=z==old;c['anchor']+=fast;c['hidden_anchor']+=fast*(z>old)
        cont=last==(tri,a-1) and a%320!=0
        last=tri,a
        if a%8==0:
            block=[];entry=cache.get(a//8);lead=cont and entry and time-entry[0]>=24
        elif not cont:block=[]
        if len(block)!=a%8:continue
        block.append((z,old,fast))
        if len(block)!=8:continue
        c['aligned8']+=1
        c['hidden8']+=all(n>o for n,o,_ in block)
        near=min(n for n,_,_ in block)
        far=max(o for _,o,_ in block)
        c['oracle8']+=near>far
        if not lead or cache.get(a//8)!=entry:continue
        bound=entry[1]
        assert bound>=far,(a,bound,far)
        for shift in (0,6,8,11,64):
            def q(v):
                if shift==64:return min(31,max(0,(v-1024)>>6))
                if shift==6:return v>>6
                return min(v>>shift,31) if shift else v
            if q(near)>q(bound):
                assert all(n>o for n,o,_ in block)
                c['hit'+str(shift)]+=1
                if all(f for _,_,f in block):c['fast'+str(shift)]+=1
    assert c['frames'] and c['bands']==9*c['frames'],c
    return c
if __name__=='__main__':
    fields='frames bands samples again ties hidden anchor hidden_anchor aligned8 hidden8 oracle8 hit0 hit6 hit8 hit11 hit64 fast6 fast8 fast11 fast64'.split()
    print('cart',*fields,sep=',')
    for p in sys.argv[1:]:
        c=analyze(p)
        print(Path(p).stem,*(c[f] for f in fields),sep=',',flush=True)
