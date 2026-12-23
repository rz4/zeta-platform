"""Cold-boot paired carts with per-vertex attributes and unknown camera."""
import tempfile,copy
from pathlib import Path
from zeta import asm,spec as S,silicon,cabinet
import numpy as np

def check(tex):
    V=[];A=[];F=[];pages=[]
    for row in (-62000,-12000,36000):
        v=[(-52000,row,0),(52000,row,4200),(52000,row+31000,0),(-52000,row+31000,-3800)]
        a=[0,31,31+31*256,31*256] if tex else [0xfc2250,0x40f0a0,0x8080e0,0xffe050]
        def tris(n):
            return [n|((n+1)<<10)|((n+2)<<20),0xffbbcc,n|((n+2)<<10)|((n+3)<<20),0xaabbff]
        body=[4|(2<<9)|(511<<18)]+[x for t in v for x in t]+a+tris(0)
        pages+=body+[0]*(1024-len(body))
        F+=tris(len(V)//3);V.extend(x for t in v for x in t);A+=a
    lines=[]
    def put(tag,at,w):
        for j in range(0,len(w),16):lines.append(f'{tag} {at+j} '+' '.join(str(int(x)&0xffffffff) for x in w[j:j+16]))
    put('.cram',0,pages)
    put('.data',64,[12,6]+V+A+F)
    put('.data',S.OL_BASE+1,[0xa7030000,0,0,262144,0,(S.OBJ_TEX if tex else S.OBJ_GOURAUD)|S.OBJ_EDGE])
    if tex:
        put('.data',S.TEX_SRC,[5500])
        put('.data',5500,[((i*29+10)%32767)|(((i*91+117)%32767)<<16) for i in range(680)])
    lines.extend(['load 16','jnz ready'])
    for adr,val in [(S.DMA_SRC,0),(S.DMA_DST,1024),(S.DMA_LEN,3072),(S.DMA_GO,1),(S.FAR_ADDR,0),(S.FAR_DMEM,1024),(S.FAR_LEN,3072),(S.FAR_GO,S.FAR_STORE),(16,1)]:
        lines.extend([f'push {val}',f'store {adr}'])
    lines+=['halt','ready:','load 16','push 1','eq','jz go','push 2','store 16','halt','go:','push 1',f'store {S.OL_BASE}','load 1',f'store {S.CAM_PITCH}','halt']
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'materials.zol';path.write_text('\n'.join(lines)+'\n')
        c=asm.assemble(path)
    oracle=copy.deepcopy(c);oracle['dmem'][str(S.OL_BASE+1)]=64
    s=silicon.SiliconMachine(c); v=cabinet.VirtualMachine(oracle)
    try:
        for i,pad in enumerate([0,0,1,9,1001,45,2]):
            s.frame(pad);v.frame(pad)
            np.testing.assert_array_equal(s.framebuffer(),v.framebuffer(),err_msg=str((tex,i)))
            np.testing.assert_array_equal(s.audio(),v.audio())
            if i==2: assert len(np.unique(s.framebuffer().reshape(-1,3),axis=0))>12
        print('PASS','texture' if tex else 'Gouraud','7 frames')
    finally:s.close()
if __name__=='__main__':
    check(False);check(True)
