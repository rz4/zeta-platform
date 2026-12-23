"""how much of a program could hide under the paint before it, and what stops it: Astra's overlap.py rules, relaxed one at a time.
argv: trace, frames to skip at the start, out.csv, window"""
import sys,csv,collections; sys.path.insert(0,'wt-tsrc')
from zeta import spec as S
sys.path.insert(0,'../frontier34/kit/Frontier34'); import overlap
OL=(S.OL_BASE,S.OL_BASE+1+6*64)
def kind(a):
    if OL[0]<=a<OL[1]: return 'object list'
    if S.DL_BASE<=a<S.DL_BASE+1+7*S.DL_MAX: return 'triangle list'
    if a>=14600: return 'registers and tables'
    if a<S.USER_BASE or 12250<=a<S.DL_BASE: return 'registers and tables'
    return 'game memory the paint read'
# each policy forgives what the ones before it did, and one thing more
P=(('nothing forgiven',set()),('lists and registers kept twice',{'object list','triangle list','registers and tables'}),('and meshes in data memory kept twice',{'object list','triangle list','registers and tables','game memory the paint read'}),
   ('and answers a frame late',{'object list','triangle list','registers and tables','game memory the paint read','feedback'}),('and program pages fetched beside',{'object list','triangle list','registers and tables','game memory the paint read','feedback','MISS'}))
def pair(p,n):
    reads={a for t,o,a in p['events'] if t>=p['GPU'] and o=='BR'}; writes={a for t,o,a in p['events'] if t>=p['GPU'] and o=='BW'}
    vm=n['END']-n['VM']; paint=p['TAIL']-p['GPU']; lim=min(vm,paint); serial=(p['FIN']+1-p['GPU'])+(n['clk']-(n['FIN']+1-n['GPU'])); first={}
    for t,o,a in n['events']:
        d=t-n['VM']
        if not 0<=d<lim: continue
        k=o if o in('FAR','MISS') else 'feedback' if o in('R','W') and a in writes else kind(a) if o=='W' and a in reads else None
        if k and k not in first: first[k]=(d,a)
    out=[]
    for name,ok in P:
        b=min(((v[0],k,v[1]) for k,v in first.items() if k not in ok),default=(lim,'none',0)); out.append((name,serial,vm,paint,b[0],serial-b[0],b[1],b[2]))
    return out
prev=None; w=csv.writer(open(sys.argv[3],'a')); skip=int(sys.argv[2])
for i,n in enumerate(overlap.read(sys.argv[1])):
    if prev is not None and i>skip: [w.writerow([sys.argv[4],i,*r]) for r in pair(prev,n)]
    prev=n
