"""random scenes of streamed pages (A7 and A8), OBJ_CART meshes and ordinary meshes together, in any list order, under a camera
that moves and turns; law (pages as ordinary meshes) against silicon, picture and sound. Some frames pass through the near plane.
argv: first seed, count. SLOT=n: the pages start at far page n (16340: they straddle the window the SRAM holds, frontier 36). PRESSURE=1 repeats the objects until their vertices are well past the cache's 3,832. ALLBANDS=1 sends every A8 to group zero. Every frame also asks PICK and VIS and wears the answers of
the frame before as a triangle's colour, so a wrong answer is a wrong picture. Streamed models are flat or Gouraud (A8's page
format here is flat only), culled or not, outlined or not."""
import sys,random,copy,os; sys.path[:0]=['.','experiments/frontier30']
import tempfile
from pathlib import Path
from zeta import cabinet,silicon,spec,asm
from track30 import encode_groups
M=0xffffffff; ONE=65536; FR=5
CAMS=(spec.CAM_X,spec.CAM_Y,spec.CAM_Z,spec.CAM_YAW,spec.CAM_PITCH,spec.CAM_ROLL)
full=[0]; LO=10 if os.environ.get('PRESSURE') else 3
def go(seed):
    r=random.Random(seed); dm={}; cram=[]; far={}; at=[600]; slot=int(os.environ.get('SLOT',0))
    def put(a,w):
        for i,v in enumerate(w): dm[a+i]=v&M
    def alloc(n):
        a=at[0]; assert a+n<12000; at[0]+=n; return a
    def mesh(c,h,w,t):
        V=[(int((i/(c-1)-.5)*w*ONE)+r.randrange(-900,900),int((j/(h-1)-.5)*t*ONE)+r.randrange(-900,900),r.randrange(-9000,9000)) for j in range(h) for i in range(c)]
        F=[x for j in range(h-1) for i in range(c-1) for a in (j*c+i,) for x in ((a,a+1,a+c+1),(a,a+c+1,a+c))]
        r.shuffle(F); return V,[(f,r.randrange(1<<24)) for f in F]
    close=r.random()<.35
    cam=[[int(r.uniform(-.5,.5)*ONE),int(r.uniform(-.4,.4)*ONE),int(r.uniform(-1,3.6 if close else 1)*ONE),r.randrange(-60,60)&1023,r.randrange(-30,30)&1023,r.randrange(-20,20)&1023] for _ in range(FR)]
    for k,a in enumerate(CAMS): put(40+k*FR,[c[k] for c in cam])
    things=[]                                       # (law's words, the chip's words by frame, faces, paged)
    for _ in range(r.choice((1,2,3))):              # streamed
        V,F=mesh(r.randrange(LO,13),r.randrange(LO,13),r.uniform(.4,3),r.uniform(.4,3)); mb=alloc(2+3*len(V)+2*len(F))
        put(mb,[len(V),len(F)]+[c for v in V for c in v]+[x for (a,b,c),k in F for x in(a|b<<10|c<<20,k)])
        n=r.choice((1,2,3)); z=-(-len(F)//n); pages=[]
        for i in range(0,len(F),z):
            P=F[i:i+z]; ids=sorted({q for f,_ in P for q in f}); ix={v:j for j,v in enumerate(ids)}; pages.append(([V[q] for q in ids],[(*(ix[q] for q in f),k) for f,k in P]))
        o=[int(r.uniform(-1.6,1.6)*ONE),int(r.uniform(-1,1)*ONE),int(r.uniform(3,6)*ONE),r.randrange(1024)]
        miss=r.randrange(FR) if r.random()<.5 else -1                  # one frame the table does not know
        pose=[(o[3],0,0,o[0],o[1],o[2],*c) for c in cam]; ram,sel=encode_groups(slot,pages,[[p] for i,p in enumerate(pose) if i!=miss])
        far.update(ram); things.append((mb,o,0,[0xA8000000|len(pages)<<19|slot if os.environ.get('ALLBANDS') else sel(p) for p in pose],len(F),1))
        if r.random()<.5: things.append((mb,[int(r.uniform(-1.6,1.6)*ONE),int(r.uniform(-1,1)*ONE),int(r.uniform(3,6)*ONE),0],0,[0xA7000000|len(pages)<<16|slot]*FR,len(F),1))
        slot+=len(pages)
        if r.random()<.5:                           # a Gouraud one, all bands or measured
            G=[r.randrange(1<<24) for _ in V]; mg=alloc(2+4*len(V)+2*len(F)); put(mg,[len(V),len(F)]+[c for v in V for c in v]+G+[x for (a,b,c),k in F for x in(a|b<<10|c<<20,k)]); g0=slot
            for i in range(0,len(F),40):
                P=F[i:i+40]; ids=sorted({q for f,_ in P for q in f}); ix={v:j for j,v in enumerate(ids)}
                w=[len(ids)|len(P)<<9|511<<18]+[c&M for q in ids for c in V[q]]+[G[q] for q in ids]+[x for (a,b,c),k in P for x in(ix[a]|ix[b]<<10|ix[c]<<20,k)]; assert len(w)<=1024
                far.update({slot*1024+j:v for j,v in enumerate(w)}); slot+=1
            things.append((mg,[int(r.uniform(-1.6,1.6)*ONE),int(r.uniform(-1,1)*ONE),int(r.uniform(3,6)*ONE),r.randrange(1024)],spec.OBJ_GOURAUD,[0xA7000000|(slot-g0)<<16|g0]*FR,len(F),1))
    for _ in range(r.choice((1,2,4))):              # actors: a mesh each from the cart, two poses
        V,F=mesh(r.randrange(LO-1,12),r.randrange(LO-1,12),r.uniform(.3,1.2),r.uniform(.3,1.4)); vs=[]
        for p in range(2):
            h=[(c+(p*3000 if i%3==0 else 0))>>4 for i,c in enumerate(c for v in V for c in v)]; h+=[0]*(len(h)&1); vs.append(len(cram)); cram+=[(h[i]&65535)|(h[i+1]&65535)<<16 for i in range(0,len(h),2)]
        fs=len(cram); cram+=[a|b<<10|c<<20 for (a,b,c),_ in F]; cc=[r.randrange(1<<15) for _ in F]; cc+=[0]*(len(cc)&1); cs=len(cram); cram+=[cc[i]|cc[i+1]<<16 for i in range(0,len(cc),2)]
        for v in vs:
            mb=alloc(5); put(mb,[len(V)|len(F)<<16,v,fs,cs,4])
            for _ in range(r.choice((1,1,3))): things.append((mb,[int(r.uniform(-1.8,1.8)*ONE),int(r.uniform(-1,1)*ONE),int(r.uniform(2.5,6)*ONE),r.randrange(1024)],spec.OBJ_CART,[mb]*FR,len(F),0))
    V,F=mesh(4,4,.8,.8); mb=alloc(2+3*len(V)+2*len(F)); put(mb,[len(V),len(F)]+[c for v in V for c in v]+[x for (a,b,c),k in F for x in(a|b<<10|c<<20,k)])
    things.append((mb,[0,0,int(3.5*ONE),r.randrange(1024)],0,[mb]*FR,len(F),0)); 
    if os.environ.get('PRESSURE'):
        src=list(things); goal=r.choice((3700,3832,4200,6000)); have=sum(dm[t[0]]&511 for t in things)
        while have<goal and len(things)<63:
            t=r.choice(src)
            if t[3][0]>>24==0xA8: continue                       # (its masks belong to its own place)
            have+=dm[t[0]]&511; things.append((t[0],[int(r.uniform(-1.8,1.8)*ONE),int(r.uniform(-1.2,1.2)*ONE),int(r.uniform(3,6)*ONE),r.randrange(1024)],*t[2:]))
        full[0]+=have>3832
    r.shuffle(things); N=len(things)
    B=spec.OL_BASE+1; dm[spec.OL_BASE]=N; law=dict(dm); chip=dict(dm); T=100; prog=[]
    for k,a in enumerate(CAMS): prog+=['load 1',f'addk {40+k*FR}','loadi',f'store {a}']
    for i,(mb,o,fl,words,_,_) in enumerate(things):
        for j,v in enumerate([mb]+o+[fl|r.choice((0,spec.OBJ_CULL))|r.choice((0,0,spec.OBJ_EDGE))]): law[B+i*6+j]=chip[B+i*6+j]=v&M
        for f in range(FR): law[T+i*FR+f]=mb; chip[T+i*FR+f]=words[f]
        prog+=['load 1',f'addk {T+i*FR}','loadi',f'store {B+i*6}']
    prog+=['push 0']+[x for a in [spec.PICK_ID,spec.PICK_Z]+[spec.VIS_BASE+i for i in range(min(N,64))] for x in('push 5','mul',f'load {a}','add')]+['push 16777215','and',f'store {spec.DL_BASE+7}']
    prog+=[f'push {r.randrange(60,260)}','load 1','push 9','mul','add',f'store {spec.PICK_X}',f'push {r.randrange(80,200)}',f'store {spec.PICK_Y}']
    for d in(law,chip): d.update({spec.DL_BASE+i:v for i,v in enumerate([1,0,0,24,0,0,24,0])})
    with tempfile.TemporaryDirectory() as td:
        q=Path(td)/'m.zol'; q.write_text('\n'.join(prog)+'\nhalt\n'); base=asm.assemble(q)
    L,C=copy.deepcopy(base),copy.deepcopy(base)
    for c,d in((L,law),(C,chip)): c['dmem']={str(a):v for a,v in d.items()}; c['cram']={str(a):v for a,v in enumerate(cram)}
    a=cabinet.VirtualMachine(L); b=cabinet.VirtualMachine(C); b.vm.far.update(far); s=silicon.SiliconMachine(C,state=b.pack()); out=[]
    for f in [*range(FR),0]: a.frame(f,0,0,0); s.frame(f,0,0,0); out.append(int((a.framebuffer()!=s.framebuffer()).any(2).sum())+int((a.audio()!=s.audio()).any()))
    s.close(); return out,N,sum(t[5] for t in things),sum(bool(t[2]&spec.OBJ_CART) for t in things),sum(t[4] for t in things),close
n=bad=near=both=0
for seed in range(int(sys.argv[1]),int(sys.argv[1])+int(sys.argv[2])):
    try: o,N,pg,ac,fa,cl=go(seed)
    except AssertionError: continue
    n+=1; near+=cl; both+=pg>0 and ac>0
    if any(o): bad+=1; print('seed',seed,'objects',N,'paged',pg,'actors',ac,'faces',fa,'close' if cl else '','pixels',o,flush=True)
print('scenes',n,'with pages and actors',both,'near the camera',near,'past the vertex cache',full[0],'that differ',bad)
