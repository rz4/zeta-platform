"""which page visits a free camera pays for, and what refusing whole back-facing pages before their bodies are fetched would save.
argv: model.obj, clocks.csv from freecam_replay.py (compact, cull 1)"""
import sys,random
from pathlib import Path
sys.path[:0]=['.',str(Path(__file__).resolve().parent),'experiments/frontier30']
import numpy as np
import pack31
from zeta import spec,gpu
v,f=pack31.read(Path(sys.argv[1])); pages,order=pack31.layout(v,f,False); clk=np.array([int(l.split(',')[1]) for l in open(sys.argv[2])],float); r=random.Random(3); T=2*np.pi/1024
cams=[(r.randrange(-30000,30000),r.randrange(-30000,30000),r.randrange(-60000,70000),r.randrange(-40,40)&1023,r.randrange(-60,60)&1023,r.randrange(1024)) for _ in range(200)]
P=[]; i=0
for p in pages:
    nv=p[0]&511; nf=p[0]>>9&511; g=np.array(order[i:i+nf])-1; i+=nf; t=v[f[g]].astype(float); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.maximum(1,np.linalg.norm(n,axis=1))[:,None]
    w=np.array(p[1:1+nv*3],dtype=np.int64); w[w>=1<<31]-=1<<32
    a=n.mean(0); a/=np.linalg.norm(a); c=(t.reshape(-1,3).min(0)+t.reshape(-1,3).max(0))/2; P.append(dict(nv=nv,nf=nf,w=3*nv+2*nf,t=t,n=n,V=w.reshape(-1,3),axis=a,cone=np.arccos(np.clip((n@a).min(),-1,1)),c=c,R=np.linalg.norm(t.reshape(-1,3)-c,axis=1).max()))
def eye(cam):                                           # the camera in the model's own space
    x,y,z=cam[0],cam[1],cam[2]-262144; a=cam[5]*T; c,s=np.cos(a),np.sin(a); return np.array([x*c-z*s,y,x*s+z*c]),np.array([x*c+z*s,y,-x*s+z*c])
def sides(E): return [((p['t'][:,0]-E)*p['n']).sum(1) for p in P]
from track30 import bands
rows=[]; signs=np.zeros(4)
for cam in cams:
    pose=(cam[5],0,0,0,0,262144,*cam[:5],0); full=[gpu._verts(p['V'],p['nv'],*pose)[0] for p in P]; vis=[];later=[];back=[];cone=[]
    i=0
    for p,pts in zip(P,full):
        nv=p['nv']; pg=pages[i]; i+=1; fw=np.array(pg[1+3*nv::2][:p['nf']]); q=np.array([(a[0],a[1]) if a is not None else (np.nan,np.nan) for a in pts],float); A,B,C=q[fw&1023],q[fw>>10&1023],q[fw>>20&1023]
        area=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(B[:,1]-A[:,1])*(C[:,0]-A[:,0]); vis.append((area<0,area>0,A,B,C))
    rows.append(vis)
# which sign the machine culls: the one that explains the clocks best
def visits(s):
    X=[]
    for vis in rows:
        b=l=0
        for p,(neg,pos,A,B,C) in zip(P,vis):
            k=neg if s else pos; b+=p['w']
            if k.any():
                y=np.concatenate([A[k,1],B[k,1],C[k,1]])/16; lo,hi=max(0,int(y.min()//32)),min(8,int(y.max()//32)); l+=p['w']*max(0,sum(1 for z in range(max(1,lo),hi+1)))
        X.append((b,l))
    return np.array(X,float)
best=None
for s in(0,1):
    X=visits(s); M=np.c_[np.ones(200),X[:,1]]; k,res,*_=np.linalg.lstsq(M,clk,rcond=None); e=clk-M@k
    if best is None or e.std()<best[0]: best=(e.std(),s,k,X)
sd,s,k,X=best; W=X[0,0]
gone=[];cone=[]
for cam,vis in zip(cams,rows):
    g=c=0; e1,e2=eye(cam)
    for p,(neg,pos,*_) in zip(P,vis):
        dead=not (neg if s else pos).any(); g+=p['w']*dead
        ok=[]
        for E in(e1,e2):
            d=p['c']-E; D=np.linalg.norm(d); ok.append(np.dot(d/D,p['axis'])*(1 if True else -1))
        p.setdefault('dots',[]).append((ok,dead,p['cone'],np.arcsin(min(1,p['R']/D))))
    gone.append(g/W)
gone=np.array(gone)
# cone test, on whichever eye and sign convention never refuses a live page
res=[]
for e in(0,1):
    for sg in(1,-1):
        ref=bad=tot=0
        for p in P:
            for ok,dead,cn,sp in p['dots']:
                refuse=sg*ok[e]>np.sin(min(np.pi/2,cn+sp)) and cn+sp<np.pi/2; tot+=p['w']; ref+=p['w']*refuse; bad+=refuse and not dead
        res.append((bad,-ref/tot,e,sg))
bad,ref,_,_=min(res)
print('pages',len(P),'words',int(W),'| later-band traffic, mean',round(X[:,1].mean()/W,2),'of one full pass')
print('clocks = %d + %.2f x later words; misses by %d on average (std)'%(k[0],k[1],sd))
print('whole pages facing away: %.0f%% of the words of band 0; a normal cone in the header finds %.0f%%, wrongly refusing %d'%(100*gone.mean(),-100*ref,bad))
new=clk-k[1]*(-ref)*W; print('estimated with the cone: median %d p95 %d max %d, over 864000 %d of 200 (measured now: median %d, %d over)'%(np.median(new),np.percentile(new,95),new.max(),(new>864000).sum(),np.median(clk),(clk>864000).sum()))
