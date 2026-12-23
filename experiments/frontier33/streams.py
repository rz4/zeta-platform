"""One frame covers invalid stream pointers, a negative SEG_BASE, valid neighbours and empty streams."""
import tempfile
from pathlib import Path
import numpy as np
from zeta import asm,silicon,spec as S,cabinet
from pack32 import actor
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'streams.zol';p.write_text('halt\n');c=asm.assemble(p)
w,h=actor();c['cram']={str(i):x for i,x in enumerate(w)}
d={S.SEG_BASE:0xffffffe0};items=[]
for i in range(12):
    v=h.copy()
    for j in [1,2,3]:v[j]+=32
    if 1<=i<=9:v[1+(i-1)%3]=[31,0x80000022,S.CRAM_WORDS+32][(i-1)//3]
    if i==10:v[0]=0
    mb=300+5*i
    d.update({mb+j:a for j,a in enumerate(v)})
    items.extend([mb,(i%4)*66000-99000,(i//4)*62000-62000,262144,0,S.OBJ_CART])
d.update({S.OL_BASE+j:a for j,a in enumerate([12]+items)})
c['dmem']={str(i):a&0xffffffff for i,a in d.items()}
v=cabinet.VirtualMachine(c);s=silicon.SiliconMachine(c)
try:
    s.frame(0);v.frame(0)
    np.testing.assert_array_equal(v.framebuffer(),s.framebuffer())
    np.testing.assert_array_equal(v.audio(),s.audio())
    assert len(np.unique(s.framebuffer().reshape(-1,3),axis=0))>2
    print('PASS first and last actor visible, nine invalid offsets, empty mesh, negative segment')
finally:s.close()
