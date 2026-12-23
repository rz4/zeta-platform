"""every request a cart can make of the machine -- both movers, the overlay, the card, the far memory -- and the fields the chip
range-checks (fog, LOD, the long list, the light table, PICK), at their limits, one past them, negative, and with a valid
value under a stray high bit. Law against silicon by picture (a checksum of what landed is a triangle's colour) and sound;
and the clocks, printed as a digest, so two trees can be compared. argv: first seed, count"""
import sys,random,tempfile,hashlib; sys.path.insert(0,'.')
from pathlib import Path
from zeta import cabinet,silicon,spec as S,asm
M=0xffffffff; FR=16; TAB=9000; BUF=4096; B=S.OL_BASE+1
REG=['DMA_SRC','DMA_DST','DMA_LEN','DMA_GO','DMA2_SRC','DMA2_DST','DMA2_LEN','DMA2_GO','OVL_SRC','OVL_DST','OVL_LEN','OVL_GO','SD_SLOT','SD_OFF','SD_DST','SD_LEN','SD_GO','FAR_ADDR','FAR_DMEM','FAR_LEN','FAR_GO','FOG_NEAR','FOG_SHIFT','LOD_FLAT','PICK_X','PICK_Y','SEG_BASE','OLX_PTR','LIGHT_TAB','FOG_RGB']
def go(seed):
    r=random.Random(seed); rows=[]
    def hi(v,lo): return v|1<<r.randrange(lo,32)
    def seat(end,n): return r.choice((end-n,end-n+1,end,end+1)) if r.random()<.35 else None
    def mem(n,lo=14):                                    # a DMEM place for n words
        q=r.random()
        if q<.55: return BUF+r.randrange(0,max(1,4096-min(n,4096)))
        if q<.7: return S.DMEM_WORDS-n+r.choice((1,2,100)) if n>16 else S.DMEM_WORDS-n+r.choice((0,1))
        return hi(BUF+r.randrange(64),lo) if q<.93 else -r.randrange(1,5000)
    def ln(top,lo): q=r.random(); return r.randrange(1,400) if q<.6 else r.choice((0,1,top,top+1,63,64,65)) if q<.8 else hi(r.randrange(1,300),lo) if q<.95 else -r.randrange(1,99)
    def go_(ok): return r.choice(ok) if r.random()<.75 else r.choice((0,0,3,5,1<<r.randrange(4,32),(1<<r.randrange(8,32))|ok[0],M))
    for f in range(FR):
        d={}
        seg=0 if r.random()<.6 else r.choice((64,-64,S.CRAM_WORDS-500,-3000,1<<22,1<<30)); d['SEG_BASE']=seg
        for p in('DMA','DMA2','OVL'):
            top=S.OVL_MAX if p=='OVL' else S.DMA_MAX; n=ln(top,16 if p=='OVL' else 13); d[p+'_LEN']=n; m=max(1,min(n,top)) if n>0 else 1
            q=r.random(); d[p+'_SRC']=r.randrange(0,3000) if q<.6 else S.CRAM_WORDS-seg-m+r.choice((0,1)) if q<.8 else hi(r.randrange(3000),22) if q<.93 else -r.randrange(1,99)
            if p=='OVL': q=r.random(); d[p+'_DST']=S.IMEM_WORDS-m+r.choice((0,1)) if q<.5 and m<S.IMEM_WORDS-4000 else hi(6000,15) if q<.75 else 6000+r.randrange(900) if m<20000 else S.IMEM_WORDS
            else: d[p+'_DST']=mem(m)
            d[p+'_GO']=go_((1,))
        n=ln(S.SD_MAX,13); d.update(SD_LEN=n,SD_SLOT=r.choice((0,1,2,7,-1)),SD_OFF=r.choice((0,5,1000,-1)),SD_DST=mem(max(1,min(n,1024))),SD_GO=go_((1,2,1|1<<4,1|2<<4)) if f%5==0 else 0)
        n=ln(S.FAR_MAX,13); q=r.random(); d.update(FAR_LEN=n,FAR_ADDR=r.randrange(5000) if q<.6 else S.FAR_WORDS-max(1,n)+r.choice((0,1)) if q<.8 else hi(100,24),FAR_DMEM=mem(max(1,min(n,4096))),FAR_GO=go_((1,2)))
        d.update(FOG_NEAR=r.choice((0,3000,20000,65536,-1)),FOG_SHIFT=r.choice((0,4,8,12,15,16,17,31,32,36,-4,8|1<<20)),FOG_RGB=r.randrange(1<<24),LOD_FLAT=r.choice((0,1,12000,40000,65535,65536,65536+9000,-1,9000|1<<31)),
          PICK_X=r.choice((0,100,160,319,320,511,512,512+160,-1,160|1<<20)),PICK_Y=r.choice((0,100,144,287,288,512+144,-1)),OLX_PTR=r.choice((0,0,0,B-1+16384,(B-1)|1<<20,-1)),LIGHT_TAB=r.choice((0,0,8600,8600|1<<14,8600|1<<28,-1)))
        rows.append([d[k]&M for k in REG])
    dm={TAB+f*len(REG)+i:v for f,row in enumerate(rows) for i,v in enumerate(row)}
    dm.update({BUF+i:(i*2654435761+seed)&M for i in range(0,4096)}); dm.update({8600+i:r.randrange(1<<32) for i in range(64)})
    # a Gouraud and a lit sheet, so fog, LOD and the light table show
    V=[]; [V.extend((int((i-2)*.5*65536),int((j-2)*.4*65536),int((i+j)*.3*65536))) for j in range(5) for i in range(5)]
    F=[x for j in range(4) for i in range(4) for a in(j*5+i,) for x in((a|(a+1)<<10|(a+6)<<20),0x808080,(a|(a+6)<<10|(a+5)<<20),0xc0c040)]
    for k,at in enumerate((600,1000)): dm.update({at+i:v&M for i,v in enumerate([25,32]+V+[r.randrange(1<<24) for _ in range(25)]+F)})
    dm.update({B-1:2,**{B+i:v&M for i,v in enumerate([600,-50000,0,262144,30,S.OBJ_GOURAUD,1000,50000,0,230000,-40&1023,S.OBJ_LIT])},S.LIGHT_AMB:8,S.LIGHT_DIF:20,S.LIGHT_DIR:0x40603A})
    dm.update({S.DL_BASE+i:v for i,v in enumerate([1,0,0,60,0,0,60,0])}); dm={a:v for a,v in dm.items() if v}
    P=[]
    for i,k in enumerate(REG): P+=['load 1',f'push {len(REG)}','mul',f'addk {TAB+i}','loadi',f'store {getattr(S,k)}']
    # what landed: every seventh word of the buffer, and the answers
    P+=['push 0','store 20',f'push {BUF}','store 21','sum:','load 20','push 5','mul','load 21','loadi','add','store 20','load 21','addk 7','store 21','load 21',f'push {BUF+4096}','lt','jnz sum',f'load 20',f'load {S.PICK_ID}','add',f'load {S.PICK_Z}','xor','dup','shr 11','xor','push 16777215','and',f'store {S.DL_BASE+7}','halt']
    with tempfile.TemporaryDirectory() as td: q=Path(td)/'q.zol'; q.write_text('\n'.join(P)+'\n'); c=asm.assemble(q)
    c['dmem']={str(a):v for a,v in dm.items()}; c['cram']={str(i):(i*40503+seed*7)&M for i in range(8000)}
    c['sd']={s:{i:(i*s*7919+seed)&M for i in range(2048)} for s in(0,1,2)}
    e=tempfile.TemporaryFile('w+'); a=cabinet.VirtualMachine(c); s=silicon.SiliconMachine(c,env={'ZETA_CLK':'1'},stderr=e); out=[]; pics=set()
    for f in range(FR): a.frame(f,0,0,0); s.frame(f,0,0,0); x=a.framebuffer(); pics.add(x.tobytes()); out.append(int((x!=s.framebuffer()).any(2).sum())+int((a.audio()!=s.audio()).any()))
    s.close(); e.seek(0); return out,[int(l.split()[1]) for l in e if l.startswith('CLK ')],len(pics)
bad=0; h=hashlib.sha256(); pics=0
for seed in range(int(sys.argv[1]),int(sys.argv[1])+int(sys.argv[2])):
    o,k,p=go(seed); h.update(repr(k).encode()); pics+=p
    if any(o): bad+=1; print('seed',seed,'pixels',o,flush=True)
print('carts',sys.argv[2],'frames',FR*int(sys.argv[2]),'distinct pictures',pics,'that differ from the law',bad,'clocks',h.hexdigest()[:16])
