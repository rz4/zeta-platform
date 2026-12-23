"""Solar Gate. Self-contained A7 and A8 demo generator and cold-start comparison."""
from pathlib import Path
import math, struct, copy, sys, tempfile
from zeta import cabinet, asm, spec as S
from track30 import encode_groups
import numpy as np
D=Path(__file__).resolve().parent
U=65536
def q(a):return int(round(a*U))
def point(p):return tuple(map(q,p))
def scene():
    pages=[([],[]) for _ in range(8)]
    def poly(k,col,*pts):
        v,f=pages[k]; a=len(v)
        v.extend((q(x),q(y),q(z-4)) for x,y,z in pts)
        for i in range(1,len(pts)-1):f.append((a,a+i,a+i+1,col))
    def rect(k,c,x,y,w,h,z):
        poly(k,c,(x,y,z),(x+w,y,z),(x+w,y+h,z),(x,y+h,z))
    # Sky and disc
    for i,c in enumerate([0x171736,0x29204a,0x472858,0x723358,0xa94456,0xd45d55,0xf5865d,0xffbb69]):
        rect(0,c,-23,10-2*i,46,2,18)
    for i in range(28):
        x=(i*71%101-50)*.24;y=3+(i*47%83)*.09
        rect(0,0xffddbd,x,y,.045,.045,17)
    for j in range(17):
        a=math.pi*j/17;b=math.pi*(j+1)/17
        x,y=2.85*math.sin(a),2.85*math.cos(a)
        u,w=2.85*math.sin(b),2.85*math.cos(b)
        gap=.035 if j>9 else 0
        poly(1,0xffeda3 if j<9 else 0xffcc70,(-x,y+2.7,15),(x,y+2.7,15),(u,w+2.7+gap,15),(-u,w+2.7+gap,15))
    for i in range(14):
        x=-12+i*1.65
        poly(2,0x532951,(x-1,-3,13),(x+.8,.45+(i*5%7)*.24,13),(x+2.8,-3,13))
        poly(2,0x894060,(x+.8,.45+(i*5%7)*.24,13),(x+2.8,-3,13),(x+1,-3,13))
    def floor(k,c,x1,x2,z1,z2,y):
        poly(k,c,(x1,y,z1),(x2,y,z1),(x2,y,z2),(x1,y,z2))
    floor(3,0x151328,-16,16,1.4,14,-1.2)
    for j in range(11):
        z=1.7+j*.99
        floor(3,0x353252 if j%2 else 0x2b2947,-1.35,1.35,z,z+.96,-1.18)
        for s in (-1,1):
            x=1.27*s
            floor(3,0xf59354,x-.025,x+.025,z,z+.91,-1.16)
    for k,s in [(4,-1),(5,1)]:
        for j,z in enumerate([2.8,4.4,6.3,8.5,11]):
            x=s*1.65; h=2.8+.17*j
            rect(k,0x221b39,x-.25,-1.21,.5,h,z)
            rect(k,0x392b50,x-.16,-1.12,.32,h-.25,z-.012)
            rect(k,0xfe8851,x-.03,-.5,.06,h-.9,z-.025)
            rect(k,0xffb652,x-.25,h-1.46,.5,.07,z-.02)
            xx=x-.25*s
            poly(k,0x643852,(xx,-1.2,z),(xx,h-1.2,z),(xx,h-1.2,z+.6),(xx,-1.2,z+.6))
            poly(k,0x271932,(x-.25,h-1.2,z),(x+.25,h-1.2,z),(x,h-.75,z+.2))
    for i in range(18):
        a=math.pi*i/18;b=a+.155
        def arc(rad,t):return (rad*math.cos(t),rad*math.sin(t)-.1,6)
        poly(6,0xffce77 if i%3 else 0xff8257,arc(1.95,a),arc(2.1,a),arc(2.1,b),arc(1.95,b))
    for j in range(10):
        x=(j-5)*.14
        floor(7,0x684066,x,x+.075,1.7,12,-1.15)
    return pages

def mesh(v,f):
    return [len(v),len(f)]+[a for p in v for a in p]+[w for a,b,c,col in f for w in (a|(b<<10)|(c<<20),col)]
def halves(h):
    return [(a&65535)|((b&65535)<<16) for a,b in zip(h[::2],h[1::2])]
def actor(t):
    v=[(0,.34,0),(-.24,0,0),(0,-.36,0),(.24,0,0),(0,0,-.24),(0,0,.24)]
    f=[(i,(i+1)%4,k,c) for k in (4,5) for i,c in enumerate([0x70f8f8,0x1878b8,0x2858a0,0xf0f8f8])]
    for s in (-1,1):
        j=len(v);v.extend([(.18*s,.1,0),(.74*s,t,.06),(.32*s,-.13,.01)])
        f.append((j,j+1,j+2,0x38d8e8))
    return [point(p) for p in v],f
def generate(mode):
    stock=mode=='A7'
    pages=scene()
    seq=[2*math.pi*i/64 for i in range(64)]
    poses=[(0,0,0,0,0,4*U,q(.17*math.sin(t)),0,q(.12*math.sin(2*t)),round(6*math.sin(t))&1023,round(4*math.sin(2*t))&1023,round(2*math.cos(t))&1023) for t in seq]
    groups=[poses[i:i+2] for i in range(0,60,2)]
    far,sel=encode_groups(0,pages,groups)
    L=[]; cmds=[]
    def data(a,vs,kind='.data'):
        for i in range(0,len(vs),16):L.append(kind+' '+str(a+i)+' '+' '.join(str(n&0xffffffff) for n in vs[i:i+16]))
    data(1024,[far.get(i,0) for i in range(8192)],'.cram')
    data(S.CLEAR_SET,[0x19152d])
    obj=S.OL_BASE+1
    for i,(v,f) in enumerate(pages):
        m=mesh(v,f)
        assert len(m)<800
        data(obj+6*i,[5400+800*i,0,0,4*U,0,0])
    data(obj+48,[12000,0,q(-.12),q(2.8),0,0 if stock else S.OBJ_CART])
    for i,t in enumerate([.22,.08,-.12,.08]):
        v,f=actor(t)
        if stock:data(12000+64*i,mesh(v,f))
        else:data(32*i,halves([a for p in v for a in p]),'.cram')
    if not stock:
        data(160,[a|b<<10|c<<20 for a,b,c,col in f],'.cram')
        data(192,halves([((c>>19)<<10)|(((c>>11)&31)<<5)|((c>>3)&31) for *_,c in f]),'.cram')
        data(12000,[len(v)|(len(f)<<16),0,160,192,0])
    def write(a,n):cmds.extend([f'push {n}',f'store {a}'])
    def indexed(dst,base,values):
        data(base,values)
        cmds.extend(['load 19',f'addk {base}','loadi',f'store {dst}'])
    cmds.extend(['load 16','push 2','lt','jz waitcopy','load 16','shl 12','addk 1024',f'store {S.DMA_SRC}'])
    for a,n in [(S.DMA_DST,1024),(S.DMA_LEN,4096),(S.DMA_GO,1)]:write(a,n)
    cmds.extend(['load 16','shl 12',f'store {S.FAR_ADDR}'])
    for a,n in [(S.FAR_DMEM,1024),(S.FAR_LEN,4096),(S.FAR_GO,S.FAR_STORE)]:write(a,n)
    cmds+=['jmp advance','waitcopy:','load 16','push 2','eq','jz draw','advance:','load 16','addk 1','store 16','halt','draw:']
    write(S.OL_BASE,9)
    cmds+=['load 17','shr 2','push 63','and','store 19']
    for i,dest in enumerate([S.CAM_X,S.CAM_Y,S.CAM_Z,S.CAM_YAW,S.CAM_PITCH,S.CAM_ROLL]):
        indexed(dest,128+i*64,[p[6+i] for p in poses])
    indexed(obj+48 if stock else 12001,512,[(12000+64*((j//2)%4)) if stock else 32*((j//2)%4) for j in range(64)])
    indexed(obj+50,576,[q(-.12+.09*math.cos(3*t)) for t in seq])
    indexed(obj+52,640,[round(40*math.sin(t))&1023 for t in seq])
    indexed(obj,704,[0xa7080000 if stock else sel(p) for p in poses])
    cmds+=['load 1','push 16','and','jnz end','load 1','push 4','and','jz right','load 17','addk -4','store 17','jmp end','right:','load 1','push 8','and','jz auto','load 17','addk 4','store 17','jmp end','auto:','load 17','addk 1','store 17','end:','halt']
    path=D/('SolarGate-'+mode+'.zol')
    path.write_text('\n'.join(L+cmds)+'\n')
    return asm.assemble(path)

def binary(cart):
    def dense(key,n):
        out=[0]*n
        for a,w in cart[key].items():out[int(a)]=w
        return out
    i,d=S.IMEM_WORDS,S.DMEM_WORDS
    words=cart['imem']+[0]*(i-len(cart['imem']))+dense('dmem',d)+dense('cram',9216)
    file=D/(cart['name']+'.zbin')
    file.write_bytes(struct.pack('<%dI'%len(words),*words))
    raw=struct.unpack('<%dI'%len(words),file.read_bytes())
    return dict(name=cart['name'],imem=list(raw[:i]),dmem={str(k):w for k,w in enumerate(raw[i:i+d]) if w},cram={str(k):w for k,w in enumerate(raw[i+d:]) if w},sd={})
def reference(c):
    oracle=copy.deepcopy(c)
    for i,page in enumerate(scene()):
        for j,w in enumerate(mesh(*page)):oracle['dmem'][str(5400+i*800+j)]=w&0xffffffff
    for j in range(64):oracle['dmem'][str(704+j)]=5400
    return cabinet.VirtualMachine(oracle)
def check(mode,steps=12):
    from zeta import silicon
    c=binary(generate(mode))
    ref=reference(c)
    with tempfile.TemporaryFile() as log:
        sim=silicon.SiliconMachine(c,env={'ZETA_CLK':'1'},stderr=log)
        try:
            for i in range(steps):
                pad=0 if i<3 else (4 if i<=7 else 16 if i<=9 else 8)
                ref.frame(pad);sim.frame(pad)
                out=sim.framebuffer()
                if i==4:
                    from PIL import Image
                    Image.fromarray(out).resize((640,576),0).save(D/(mode+'.png'))
                diff=int(np.any(out!=ref.framebuffer(),axis=2).sum())
                print(i,pad,'different pixels',diff,flush=True)
                if diff:raise ValueError('picture mismatch')
                np.testing.assert_array_equal(sim.audio(),ref.audio())
                if i>=5:assert len(np.unique(out.reshape(-1,3),axis=0))>=12
        finally:sim.close()
        log.seek(0)
        clocks=[int(l.split()[1]) for l in log.read().decode().splitlines() if l.startswith('CLK ')]
        assert len(clocks)==steps
        print('cycles',clocks,'peak',max(clocks))
if __name__=='__main__':check(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 12)
