"""Local word-level equivalences for the F33 cuts. pip install z3-solver.
These proofs cover the equations below, not RTL state or FPGA placement."""
from z3 import *
def prove(label,bad):
    s=Solver();s.add(bad)
    result=s.check()
    if result!=unsat:raise AssertionError((label,result,s.model() if result==sat else '?'))
    print('PASS',label)
def lo(x,k):return Extract(k-1,0,x)
def compact(x,k):return If(UGE(x,1<<k),BitVecVal(1<<k,32),BitVecVal(0,32)) | (x&((1<<k)-1))
def bounded(x,n,k,bits,limit):
    return And(ULT(x,1<<k),ULE(ZeroExt(1,lo(x,k))+ZeroExt(k+1-bits,lo(n,bits)),limit))
src,seg,dst,n,x=BitVecs('src seg dst n x',32)
eff=src+seg
for tag,k,bits,maximum in [('dma',14,13,4096),('overlay',15,16,32768),('sd',14,13,1024)]:
    ok=And(n!=0,ULE(n,maximum),dst>=0,ULE(dst+n,1<<k))
    if tag!='sd':ok=And(ok,src>=0,eff>=0,ULE(eff+n,4063248))
    for fields,limits in ((True,False),(False,True),(True,True)):
        d=compact(dst,k) if fields else dst
        m=compact(n,bits) if fields else n
        z=And(m!=0,ULE(m,maximum),bounded(d,m,k,bits,1<<k) if limits else And(d>=0,ULE(d+m,1<<k)))
        if tag!='sd':
            z=And(z,src>=0,bounded(eff,m,22,bits,4063248) if limits else And(eff>=0,ULE(eff+m,4063248)))
        prove((tag,fields,limits),Or(z!=ok,And(ok,Or(m!=n,d!=dst))))
for k in (2,5,8,9,13,14,16,24):
    y=compact(x,k)
    prove(('sweep',k),Or((x==0)!=(y==0),lo(x,k)!=lo(y,k),And(ULT(x,1<<k),x!=y),UGE(x,1<<k)!=UGE(y,1<<k)))
prove('mesh stream including negative segment and zero length',
      And(ULE(n,512),And(src>=0,eff>=0,ULE(eff+n,4063248))!=And(src>=0,bounded(eff,n,22,10,4063248))))
a,b=BitVecs('a b',50)
den=SignExt(1,a)-SignExt(1,b)
mag=lambda t:If(t<0,-t,t)
prove('clip crossing incl zero and most negative value',
      And((a<0)!=(b<0), Or((den<0)!=(a<0),mag(den)!=ZeroExt(1,mag(a))+ZeroExt(1,mag(b)))))
prove('dma counter reload, last word and burst size',
      And(ULE(n,32768),Or((n==0)!=(lo(n,16)==0),UGE(n,64)!=UGE(lo(n,16),64),
      And(n!=0,n-1!=ZeroExt(16,lo(n,16)-1)))))
