"""placed plates (lit and plain) and the program's own far words around the top of the far memory: the last 32,768 words live
in the SRAM (frontier 36), so runs start below the window, inside it, and wrap past its end; while the program, longer than
its cache, is fetched from the SDRAM. Law against silicon, picture and sound. argv: first seed, count"""
import sys,random; sys.path.insert(0,'.')
import numpy as np
from zeta import cabinet,silicon,spec as S,asm
import tempfile
from pathlib import Path
M=0xffffffff; W=S.FAR_WORDS; WIN=W-32768
def go(seed):
    r=random.Random(seed); d={}; far={}; n=r.choice((1,2,4)); d[S.PLATE_BASE]=n
    for i in range(n):
        lit=r.random()<.4; w,h=r.randrange(1,340),r.randrange(1,200); st=r.choice((0,w*(1+lit),w*(1+lit)+r.randrange(40)))
        a=r.choice((WIN-r.randrange(1,9000),WIN-1,WIN,WIN+r.randrange(30000),W-1,W-r.randrange(1,9000)))
        o=S.PLATE_BASE+1+4*i; d.update({o:a,o+1:(r.randrange(-60,280)&65535)<<16|r.randrange(-90,310)&65535,o+2:h<<16|w,o+3:st|(S.PLATE_LIT if lit else 0)})
    ws=[r.getrandbits(32) for _ in range(997)]
    for a in [*range(WIN-12000,W),*range(0,70000)]: far[a]=ws[a%997]&(0x0fffffff if a%7 else M)
    d[S.LIGHT_TAB]=9000; d.update({9000+i:r.randrange(33) for i in range(256)})
    # the program: far words read, changed and written across the edge, a long way round so the lines miss
    prog=[]
    for k in range(r.choice((60,300,900))):
        a=r.choice((WIN-2,WIN-1,WIN,WIN+1,W-1,W-2,0,WIN+r.randrange(32768),r.randrange(W)))
        d[400+k]=a&0xffffff; prog+=[f'load {400+k}','ldf',f'load {200+k%50}','add',f'store {200+k%50}']
        if r.random()<.5: prog+=[f'load {200+k%50}','load 1','add',f'load {400+k}','stf']
    prog+=['push 0']+[x for k in range(50) for x in(f'load {200+k}','add')]+['push 16777215','and',f'store {S.DL_BASE+7}']
    d.update({S.DL_BASE+i:v for i,v in enumerate([1,0,0,24,0,0,24,0])})
    with tempfile.TemporaryDirectory() as td:
        q=Path(td)/'m.zol'; q.write_text('\n'.join(prog)+'\nhalt\n'); c=asm.assemble(q)
    c['dmem']={str(a):v&M for a,v in d.items()}
    a=cabinet.VirtualMachine(c); a.vm.far.update(far); s=silicon.SiliconMachine(c,state=a.pack()); out=[]
    for f in range(4): a.frame(f,0,0,0); s.frame(f,0,0,0); out.append(int((a.framebuffer()!=s.framebuffer()).any(2).sum())+int((a.audio()!=s.audio()).any()))
    lit=int((a.framebuffer()!=a.framebuffer()[0,0]).any(2).sum()); s.close(); return out,lit
bad=n=drew=0
for seed in range(int(sys.argv[1]),int(sys.argv[1])+int(sys.argv[2])):
    o,l=go(seed); n+=1; drew+=l>0
    if any(o): bad+=1; print('seed',seed,o,flush=True)
print('carts',n,'that drew',drew,'that differ',bad)
