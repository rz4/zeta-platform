"""textured faces of every kind over a backdrop: divide a pixel, one mip a span, anchors; wrapped, joined, tinted, blended, outlined;
slivers, faces behind faces, faces across the near plane; pages, plates and fog on and off. Law against silicon, picture and
sound; and a digest of the clocks, so two trees can be compared. argv: first seed, count"""
import sys,random,tempfile,hashlib; sys.path.insert(0,'.')
from pathlib import Path
from zeta import cabinet,silicon,spec as S,asm
M=0xffffffff; B=S.OL_BASE+1
def go(seed):
    r=random.Random(seed); d={}; at=600; N=0
    kinds=[S.OBJ_TEX,S.OBJ_TEX|S.OBJ_LODSPAN]
    for _ in range(r.choice((2,4,7))):
        t=r.random(); tex=t<.8; n=r.choice((1,2,4)); w,h=r.choice(((3.,2.),(.8,.8),(6.,.02),(.02,5.),(4.,4.),(1.5,.3))); V=[];A=[]
        for j in range(n+1):
            for i in range(n+1): V+=[int((i/n-.5)*w*65536)+r.randrange(-300,300),int((j/n-.5)*h*65536),int(r.uniform(-.6,.6)*65536)]; A.append((r.randrange(0,128) if t<.25 else int(31*i/n))|(r.randrange(0,128) if t<.25 else int(31*j/n))<<8 if tex else r.randrange(1<<24))
        F=[x for j in range(n) for i in range(n) for a in(j*(n+1)+i,) for x in(a|(a+1)<<10|(a+n+2)<<20,r.randrange(1<<24)|r.choice((0,0,8<<24)),a|(a+n+2)<<10|(a+n+1)<<20,r.randrange(1<<24))]
        m=[(n+1)**2,2*n*n]+V+A+F
        if at+len(m)>5000: break
        fl=(r.choice(kinds)|r.choice((0,0,S.OBJ_WRAP))|r.choice((0,0,S.OBJ_TINT))|r.choice((0,0,0,S.OBJ_JOIN))|r.randrange(3)<<S.OBJ_PAGE_SHIFT if tex else S.OBJ_GOURAUD)|r.choice((0,S.OBJ_CULL))|r.choice((0,0,0,S.OBJ_BLEND))|r.choice((0,0,0,S.OBJ_EDGE))
        d.update({at+i:v for i,v in enumerate(m)})
        for _ in range(r.choice((1,2))):
            d.update({B+6*N+i:v for i,v in enumerate([at,int(r.uniform(-1.5,1.5)*65536),int(r.uniform(-1,1)*65536),int(r.choice((r.uniform(.3,2),r.uniform(2,8)))*65536),r.randrange(1024)|r.randrange(1024)<<10|r.randrange(1024)<<20 if r.random()<.6 else 0,fl])}); N+=1
        at+=len(m)
    d[S.OL_BASE]=N; d[S.TEX_ANCHOR]=r.choice((0,1,1)); d[S.LOD_FLAT]=r.choice((0,0,30000))
    if r.random()<.5: d.update({S.FOG_RGB:r.randrange(1<<24)|r.choice((0,S.FOG_DITHER)),S.FOG_NEAR:r.choice((0,8000,20000)),S.FOG_SHIFT:r.choice((8,10,12))})
    if r.random()<.6: d[S.BG_SRC]=64
    P=[]                                                  # a page a frame, and everything turns a little
    d.update({5500+680*k+i:r.randrange(1<<32) for k in range(3) for i in range(680)})
    P+=['load 1','push 3','lt','jz np','load 1',f'store {S.TEX_PAGE}','load 1','push 680','mul','addk 5500',f'store {S.TEX_SRC}','jmp go','np:','push 0',f'store {S.TEX_SRC}','go:']
    for k in range(N): P+=[f'load {B+6*k+4}',f'push {r.choice((1,3,1024,1<<20))}','add',f'store {B+6*k+4}']
    with tempfile.TemporaryDirectory() as td: q=Path(td)/'q.zol'; q.write_text('\n'.join(P+['halt'])+'\n'); c=asm.assemble(q)
    c['dmem']={str(a):v&M for a,v in d.items() if v&M}
    if S.BG_SRC in d: c['cram']={str(64+i):(r.randrange(20000,65536)<<16)|(i*7&0x7fff) for i in range(S.BG_WORDS)}
    e=tempfile.TemporaryFile('w+'); a=cabinet.VirtualMachine(c); s=silicon.SiliconMachine(c,env={'ZETA_CLK':'1'},stderr=e); out=[]
    for f in range(6): a.frame(f,0,0,0); s.frame(f,0,0,0); out.append(int((a.framebuffer()!=s.framebuffer()).any(2).sum())+int((a.audio()!=s.audio()).any()))
    s.close(); e.seek(0); return out,[int(l.split()[1]) for l in e if l.startswith('CLK ')]
bad=0; h=hashlib.sha256()
for seed in range(int(sys.argv[1]),int(sys.argv[1])+int(sys.argv[2])):
    o,k=go(seed); h.update(repr(k).encode())
    if any(o): bad+=1; print('seed',seed,'pixels',o,flush=True)
print('carts',sys.argv[2],'that differ from the law',bad,'clocks',h.hexdigest()[:16])
