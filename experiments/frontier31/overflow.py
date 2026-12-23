"""Regression only. 4*127+5 page instances. Page 513 must not reuse page 1."""
import tempfile,copy
from pathlib import Path
import numpy as np
from zeta import asm,spec as S,cabinet,silicon
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'s.zol';p.write_text('halt\n')
    src=asm.assemble(p)
body=[-13000,-9000,0,13000,-9000,0,0,9000,0,(1<<10)|(2<<20),0xe03050]
def cart(paged):
    c=copy.deepcopy(src)
    words=[5 if paged else 10]
    for i in range(5):
        ptr=0xa7000010|((127 if i<4 else 5)<<16)
        words.extend([ptr if paged else 128,0,96000-i*48000,262144,0,0])
        if not paged:words.extend([128,54000,96000-i*48000,262144,0,0])
    d={S.OL_BASE+j:w for j,w in enumerate(words)}
    d.update({128+j:w for j,w in enumerate([3,1]+body)})
    d[S.CAM_PITCH]=1
    c['dmem']={str(i):a&0xffffffff for i,a in d.items()}
    return c
v=cabinet.VirtualMachine(cart(False))
c=cart(True);b=cabinet.VirtualMachine(c)
for slot in (16,20):
    b.vm.far.update({slot*1024+j:w&0xffffffff for j,w in enumerate([3|(1<<9)|(511<<18)]+[w+(54000 if slot==20 and j in (0,3,6) else 0) for j,w in enumerate(body)])})
s=silicon.SiliconMachine(c,state=b.pack())
try:
    v.frame(0);s.frame(0)
    np.testing.assert_array_equal(v.framebuffer(),s.framebuffer())
    np.testing.assert_array_equal(v.audio(),s.audio())
    assert np.any(v.framebuffer()[210:])
    print('PASS 513 instances, shared slots, empty headers')
finally:s.close()
