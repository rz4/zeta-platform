"""Vesper. Original articulated winged sentinel, fully resident in FAR after boot."""
from math import sin,cos,pi,sqrt
from pathlib import Path
from zeta import spec as S,asm
from pack32 import write_binary
root=Path(__file__).resolve().parent
M=0xffffffff
pages=[];verts=faces=0
def flush():
    global V,F,verts,faces
    if V:
        w=[len(V)|(len(F)<<9)|(511<<18)]+[x for p in V for x in p]+[x for f in F for x in f]
        assert len(w)<=1024 and len(V)<=256 and len(F)<512
        pages.append(w+[0]*(1024-len(w)))
        verts+=len(V);faces+=len(F)
    V=[];F=[]
V=[];F=[]
def gem(a,b,r,d,c,u=8,n=4,glow=False):
    x,y,z=a;dx,dy,dz=[j-i for i,j in zip(a,b)]
    l=max(1e-6,sqrt(dx*dx+dy*dy));X=-dy/l;Y=dx/l
    if 3*(len(V)+u*n+2)+2*(len(F)+2*u*n)>1023:flush()
    k=len(V)
    def add(*p):V.append(tuple(round(t*65536) for t in p))
    add(*a)
    for j in range(n):
        t=(j+1)/(n+1);s=sin(pi*t)**.68
        for i in range(u):
            q=i*2*pi/u
            add(x+t*dx+X*r*cos(q)*s,y+t*dy+Y*r*cos(q)*s,z+t*dz+d*sin(q)*s)
    add(*b)
    def tri(i,j,m):
        aa,bb,cc=V[i],V[j],V[m]
        p,q,r=[h-g for g,h in zip(aa,bb)];A,B,C=[h-g for g,h in zip(aa,cc)]
        nx,ny,nz=q*C-r*B,r*A-p*C,p*B-q*A
        if nz>0:nx,ny,nz=-nx,-ny,-nz
        light=1 if glow else .29+.86*max(0,(-.5*nx+.66*ny-.57*nz)/max(1,sqrt(nx*nx+ny*ny+nz*nz)))
        color=sum(min(255,int(((c>>h)&255)*light))<<h for h in (0,8,16))
        F.append((i|(j<<10)|(m<<20),color))
    for i in range(u):
        h=k+1+i;t=k+1+(i+1)%u
        tri(k,h,t)
        for j in range(n-1):
            tri(h,h+u,t);tri(t,h+u,t+u);h+=u;t+=u
        tri(h,len(V)-1,t)
def descriptor(start):
    flush();count=len(pages)-start
    assert 0<count<=127
    return 0xa7000000|(count<<16)|start
gold=0xffbf54;ivory=0xffedd2;red=0xdb2855;blue=0x747ccb
# Body and crown
gem((0,-.55,0),(0,.56,0),.26,.19,blue,12,6)
gem((0,.35,-.09),(0,.83,-.09),.2,.17,ivory,10,5)
gem((0,.1,-.22),(0,.37,-.22),.095,.08,0x6fffff,8,3,True)
for side in (-1,1):
    def g(x,y,z,X,Y,Z,r,d,c,*args):gem((x*side,y,z),(X*side,Y,Z),r,d,c,*args)
    g(.05,-.24,0,.28,-1.03,.03,.12,.1,red)
    g(.12,-.23,-.08,.54,-.86,-.05,.105,.08,gold)
    g(.13,.37,-.06,.43,.04,-.17,.115,.09,gold)
    g(.43,.04,-.17,.32,-.26,-.21,.085,.08,ivory)
    g(.085,.65,0,.29,1.08,0,.07,.055,gold)
    g(.012,.57,-.255,.145,.6,-.24,.023,.02,0x881849,6,2,True)
    g(.015,.02,-.172,.21,.37,-.16,.04,.04,gold)
body=descriptor(0);bcount=(verts,faces)
poses=[]
for phase in (-.38,-.11,.23,.51):
    start=len(pages);verts=faces=0
    for side in (-1,1):
        for i in range(13):
            t=i/12
            ang=.53-1.55*t+phase
            x=.17+.59*(1-t);y=.23+.4*(1-t)+phase*(x-.17)
            ln=1.31-.56*t
            color=[0xffbf54,0xffede6,0xb7b8ff,0x878bdb][min(3,i//3)]
            gem((x*side,y,.2),(side*(x+ln*cos(ang)),y+ln*sin(ang),.34+.4*t+.14*phase),.105,.06,color,10,8)
        gem((side*.12,.27,.09),(side*.88,.74+.66*phase,.1),.105,.09,red)
    poses.append(descriptor(start))
    print('wing pose',verts,faces,'body',*bcount,'total',verts+bcount[0],faces+bcount[1])
moves=(len(pages)+3)//4
L=[]
def put(tag,addr,words):
    for i in range(0,len(words),16):L.append(f'{tag} {addr+i} '+' '.join(str(x&M) for x in words[i:i+16]))
put('.cram',1024,[w for p in pages for w in p]+[0]*(moves*4096-len(pages)*1024))
B=S.OL_BASE+1
put('.data',B,[body,0,0,236000,0,0,poses[0],0,0,236000,0,0])
put('.data',64,[poses[j] for j in (0,1,2,3,3,2,1,0)])
put('.data',S.CLEAR_SET,[0x0d0d25])
def e(*a):L.extend(a)
def store(a,v):e(f'push {v}',f'store {a}')
e('load 16',f'push {moves}','lt','jz gap','load 16','shl 12','addk 1024',f'store {S.DMA_SRC}')
store(S.DMA_DST,1024);store(S.DMA_LEN,4096);store(S.DMA_GO,1)
e('load 16','shl 12',f'store {S.FAR_ADDR}')
store(S.FAR_DMEM,1024);store(S.FAR_LEN,4096);store(S.FAR_GO,S.FAR_STORE)
e('jmp wait','gap:','load 16',f'push {moves}','eq','jz draw','wait:','load 16','addk 1','store 16','halt','draw:')
store(S.OL_BASE,2)
# B advances to the next pose immediately. Hands off runs at 15 pose steps/s.
e('load 18','push 7','and','addk 64','loadi',f'store {B+6}','load 1','push 32','and','jnz fast','load 19','addk 1','push 3','and','store 19','load 19','jnz ctrl','fast:','load 18','addk 1','store 18','ctrl:')
for bit,a,step,bound in [(1,S.CAM_PITCH,2,40),(2,S.CAM_PITCH,-2,40),(4,B+4,-7,0),(8,B+4,7,0),(16,S.CAM_Z,3072,72000),(256,S.CAM_Z,-3072,72000),(512,S.CAM_X,2048,60000)]:
    e('load 1',f'push {bit}','and',f'jz n{bit}',f'load {a}',f'addk {step}')
    if bound:e(f'maxi {-bound}',f'mini {bound}')
    else:e('push 1023','and')
    e(f'store {a}',f'n{bit}:')
e('load 1','push 64','and','jz end')
for a in [S.CAM_PITCH,S.CAM_Z,S.CAM_X,B+4]:store(a,0)
e('end:',f'load {B+4}',f'store {B+10}','halt')
out=root/'Vesper.zol';out.write_text('\n'.join(L)+'\n')
write_binary(asm.assemble(out),out.with_suffix('.zbin'))
print('pages',len(pages),'startup',moves+1)
(root/'pads.txt').write_text(' '.join(map(str,[0]*(moves+1)+[32]*8+[40,33,48,64]))+'\n')
