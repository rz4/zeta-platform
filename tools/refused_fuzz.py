"""crowd_fuzz.py -- random crowds about the sequencer's limits (3,832 cached vertices, 4,096 bins, the cart-mesh store, band edges): law
against silicon, frame by frame. `python3 tools/crowd_fuzz.py FIRST_SEED COUNT`. On the chip before build 128 six of sixty differ."""
import sys,random; sys.path.insert(0,'.')
import numpy as np
from zeta import cabinet,silicon,spec
def s32(v): return v&0xFFFFFFFF
hurt=[0]
def scene(seed):
    r=random.Random(seed); dm={}; cram=[]; at=16; objs=[]; meshes=[]
    def mesh(nv,nf,w,h):
        cols=max(2,int(nv**.5)); rows=max(2,nv//cols); V=[]
        for j in range(rows):
            for i in range(cols): V.append((w*(i/(cols-1)-.5)+r.uniform(-.02,.02)*w,h*(j/(rows-1)-.5)+r.uniform(-.01,.01)*h,r.uniform(-.15,.15)))
        F=[]
        for j in range(rows-1):
            for i in range(cols-1): a=j*cols+i; F+=[(a,a+1,a+cols+1),(a,a+cols+1,a+cols)]
        r.shuffle(F); return V[:256],[f for f in F[:nf]]
    N=r.choice((8,14,20,30,45,64)); small=r.random()
    for k in range(r.choice((2,4,6,8))):
        big=r.random()>small; V,F=mesh(r.randrange(100,256) if big else r.randrange(6,40),511,r.uniform(.2,2.2),r.choice((.35,.45,.5,.9,2.5)))
        kind=r.choice((0,0,0,'lit','cart','cart'))
        if kind=='cart':
            h=[int(c*65536)>>4 for v in V for c in v]; h+=[0]*(len(h)&1); vs=len(cram); cram+=[(h[i]&0xFFFF)|(h[i+1]&0xFFFF)<<16 for i in range(0,len(h),2)]
            fs=len(cram); cram+=[a|b<<10|c<<20 for a,b,c in F]; cc=[r.randrange(1<<15) for _ in F]; cc+=[0]*(len(cc)&1); cs=len(cram); cram+=[cc[i]|cc[i+1]<<16 for i in range(0,len(cc),2)]
            w=[len(V)|len(F)<<16,vs,fs,cs,4]; fl=spec.OBJ_CART
        else:
            w=[len(V),len(F)]+[s32(int(c*65536)) for v in V for c in v]+([r.randrange(1<<24) for _ in V] if kind=='g' else [])
            for a,b,c in F: w+=[a|b<<10|c<<20,r.randrange(1<<24)]
            fl=0
        if at+len(w)>12000: break
        if r.random()<.45:                      # DAMAGE: the header's verdict, and nothing after it
            d=r.choice(('nv','nf','nv0','nf0','huge'))
            if fl: w[0]={'nv':300|len(F)<<16,'nf':len(V)|600<<16,'nv0':len(F)<<16,'nf0':len(V),'huge':0xFFFFFFFF}[d]
            else: w[0 if d in('nv','nv0','huge') else 1]={'nv':300,'nf':600,'nv0':0,'nf0':0,'huge':0xFFFFFFFF}[d]
            hurt[0]+=1
        meshes.append((at,fl)); 
        if r.random()<.25: meshes.append((spec.DMEM_WORDS-r.randrange(3,40),0))   # an object whose mesh runs off the end
        for i,v in enumerate(w): dm[at+i]=v
        at+=len(w)
    snap=r.random()<.6
    for _ in range(N):
        a,fl=r.choice(meshes); z=r.choice((4.,5.,r.uniform(3,9))); y=r.uniform(-2.2,2.2)
        if snap: y=(144-(r.randrange(9)*32+16))*z/256
        yaw=0 if r.random()<.6 else r.randrange(1024)
        objs.append([a,s32(int(r.uniform(-2.6,2.6)*65536)),s32(int(y*65536)),int(z*65536),yaw,fl|r.choice((0,0,spec.OBJ_CULL,spec.OBJ_EDGE))])
    dm[spec.OL_BASE]=len(objs)
    for i,o in enumerate(objs):
        for k,v in enumerate(o): dm[spec.OL_BASE+1+i*6+k]=v
    return dm,cram,len(objs)
base=cabinet.load_cart(sys.argv[3] if len(sys.argv)>3 else 'carts/probes/seek16.zol'); bad=0; tot=[0,0]
for seed in range(int(sys.argv[1]),int(sys.argv[1])+int(sys.argv[2])):
    dm,cram,n=scene(seed); c=dict(base); c['dmem']=dm; c['cram']=(cram if isinstance(base.get('cram',[]),list) else dict(enumerate(cram)))
    a=cabinet.VirtualMachine(c); q=silicon.SiliconMachine(c)
    for f in range(2): a.frame(0,0,0,0); q.frame(0,0,0,0)
    x=int(np.any(a.framebuffer()!=q.framebuffer(),axis=2).sum()); q.close(); tot[0]+=1
    if x: bad+=1; print('seed',seed,'objects',n,'pixels differ',x,flush=True)
print(sys.argv[1:3],'scenes',tot[0],'that differ from the law',bad,'damaged meshes',hurt[0],flush=True)
