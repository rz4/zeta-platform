"""page occurrences 511, 512, 513 and on, each on its own rows: none may wear another's measurement. argv: pages drawn past the 510th"""
import sys,tempfile,copy
from pathlib import Path
import numpy as np
sys.path.insert(0,'.')
from zeta import asm,spec as S,cabinet,silicon
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'s.zol'; p.write_text('halt\n'); src=asm.assemble(p)
def tri(k): x,y=(k%5-2)*40000,(90000,-90000,45000,-45000,0)[k%5]; return [x-13000,y-9000,0,x+13000,y-9000,0,x,y+9000,0,(1<<10)|(2<<20),0xe03050+k*0x1b20]
for n in map(int,sys.argv[1:] or (1,2,3,4,5)):
    # 510 empty headers (4 x 127, then 2), then n real pages
    def cart(paged):
        c=copy.deepcopy(src); d={S.CAM_PITCH:1}; w=[]
        for _ in range(4): w+=[0xa7000100|127<<16 if paged else 128,0,0,262144 if paged else (-1<<20)&0xffffffff,0,0]
        w+=[0xa70001fe|(2<<16) if paged else 128,0,0,262144 if paged else (-1<<20)&0xffffffff,0,0]
        for k in range(n):
            d.update({128+32*k+j:v&0xffffffff for j,v in enumerate([3,1]+tri(k))}); w+=[0xa7010010+k if paged else 128+32*k,0,0,262144,0,0]
        d.update({S.OL_BASE+j:v for j,v in enumerate([5+n]+w)}); c['dmem']={str(a):v for a,v in d.items()}; return c
    v=cabinet.VirtualMachine(cart(False)); b=cabinet.VirtualMachine(cart(True))
    for k in range(n): b.vm.far.update({(16+k)*1024+j:x&0xffffffff for j,x in enumerate([3|1<<9|511<<18]+tri(k))})
    s=silicon.SiliconMachine(cart(True),state=b.pack()); v.frame(0); s.frame(0)
    print('last page is number',510+n,'pixels drawn',int((v.framebuffer()!=v.framebuffer()[0,0]).any(2).sum()),'that differ',int((v.framebuffer()!=s.framebuffer()).any(2).sum()),flush=True); s.close()
