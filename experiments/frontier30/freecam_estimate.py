import sys,os,random,tempfile,re; from pathlib import Path
R=Path.cwd(); K=Path(os.environ['VIRTUAL_KIT'])/'tools'      # run from the repo's root; sys.path[:0]=[str(R),str(R/'experiments/frontier30'),str(K)]
import numpy as np
from zeta import cabinet,silicon,spec,asm
import atlas,model
from track30 import bands
os.chdir(tempfile.mkdtemp()); V,F=model.pod(); os.chdir(R)
pages=atlas.compile_atlas(V,F); n=len(pages)
def split(p):
    h=p[0]; nv=h&511; nf=h>>9&511; w=np.array(p[1:1+nv*3],dtype=np.int64); w[w>=1<<31]-=1<<32
    return w.reshape(-1,3),3*nv+2*nf
P=[split(p) for p in pages]
sphere=[]
for v,_ in P:
    c=(v.min(0)+v.max(0))//2; sphere.append((c,int(np.ceil(np.sqrt(((v-c)**2).sum(1)).max()))+64))
def rows(y0,y1,z0,z1):
    if z0<spec.ZNEAR: return 9
    s=[144-y*256/z for y in(y0,y1) for z in(z0,z1)]; lo=max(0,int(min(s)-2)//32); hi=min(8,int(max(s)+2)//32); return max(0,hi-lo+1)
from zeta import gpu
def view(pts,pose): 
    # camera-space y and z by the same rotations, in floats: an estimate, not the law's integers
    yaw,pit,rol,ox,oy,oz,cx,cy,cz,cyaw,cp,cr=pose; T=2*np.pi/1024; q=np.asarray(pts,float)
    def ry(q,a): c,s=np.cos(a*T),np.sin(a*T); return np.stack([q[:,0]*c-q[:,2]*s,q[:,1],q[:,0]*s+q[:,2]*c],1)
    def rx(q,a): c,s=np.cos(a*T),np.sin(a*T); return np.stack([q[:,0],q[:,1]*c-q[:,2]*s,q[:,1]*s+q[:,2]*c],1)
    q=ry(q,yaw)+np.array([ox-cx,oy-cy,oz-cz]); return rx(ry(q,-cyaw),-cp)

W=sum(w for _,w in P); B9=9*W
def masks(pose): return [bands([tuple(map(int,x)) for x in v],pose) for v,_ in P]
def ex(m): return sum(w*bin(b).count('1') for b,(_,w) in zip(m,P))/B9
def mz(m): return sum(w*(1+bin(b&~1).count('1')) for b,(_,w) in zip(m,P))/B9     # band 0 always, then only the bands it measured
def sph(pose):
    s=0
    for (v,w),(c,rad) in zip(P,sphere): y,z=view([c],pose)[0][1:]; s+=w*rows(y-rad,y+rad,z-rad,z+rad)
    return s/B9
lvl=(0,0,0,0,0,262144,0,0,0,0,0,0); s0=ex(masks(lvl)); C0,C1=706868,2754463; est=lambda x:int(C0+(C1-C0)*(x-s0)/(1-s0)); print('level share',round(s0,3))
r=random.Random(3); A=[]
for _ in range(200):
    p=(r.randrange(1024),0,0,0,0,262144,r.randrange(-30000,30000),r.randrange(-30000,30000),r.randrange(-60000,70000),r.randrange(-40,40)&1023,r.randrange(-60,60)&1023,0); m=masks(p); A.append((ex(m),mz(m),sph(p)))
A=np.array(A)
for k,t in enumerate(('exact masks (baked)','measured in band 0','centre + radius')): print(t,'mean share %.3f worst %.3f | est clocks mean %d worst %d, over 864000 in %d of 200'%(A[:,k].mean(),A[:,k].max(),est(A[:,k].mean()),est(A[:,k].max()),sum(est(x)>864000 for x in A[:,k])))
pp=tuple(1 if i==10 else x for i,x in enumerate(lvl)); m=masks(pp); print('at pitch 1: exact %.3f band0 %.3f est %d'%(ex(m),mz(m),est(mz(m))))
