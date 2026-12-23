"""Guard the 11-bit header change with high-bit aliases and visible neighbours."""
from pathlib import Path
import tempfile
import numpy as np
from zeta import asm,cabinet,silicon,spec as S
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'count.zol';p.write_text('halt\n');c=asm.assemble(p)
d={S.OL_BASE:8}
for i,(nv,nf) in enumerate([(3,1),(0x10003,1),(0x80000003,1),(1027,1),(3,2049),(3,0x10001),(3,0x80000001),(3,1)]):
    mb=128+16*i
    for a,words in [(mb,[nv,nf,-9000,-14000,0,9000,-14000,0,0,14000,0,1<<10|2<<20,0xff5533]),(S.OL_BASE+1+6*i,[mb,i*30000-105000,-52000,262144,0,0])]:
        d.update({a+j:x&0xffffffff for j,x in enumerate(words)})
c['dmem']={str(a):x for a,x in d.items()}
v=cabinet.VirtualMachine(c);s=silicon.SiliconMachine(c)
try:
    s.frame(0);v.frame(0)
    np.testing.assert_array_equal(s.framebuffer(),v.framebuffer())
    assert len(np.unique(v.framebuffer().reshape(-1,3),axis=0))>1
    print('PASS six corrupt counts, two visible neighbours')
finally:s.close()
