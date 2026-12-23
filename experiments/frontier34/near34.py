"""Stress a cold cart at the forward clamp using its ordinary controls after boot.
The diagnostic changes only the initial camera Z in the two assembled images."""
import sys,hashlib,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from zeta import silicon,asm,spec as S
import pack32
k=Path(__file__).resolve().parent
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
shots=[]
for suffix in ('Exact','Fast'):
    dest=out/('Wall'+suffix)
    pack32.build(k/'Court.obj',dest,add_actor=True,depth=163840,exact_texture=suffix=='Exact')
    assert dest.with_suffix('.zbin').read_bytes()==(k/('Court'+suffix+'.zbin')).read_bytes()
    c=asm.assemble(dest.with_suffix('.zol')); c['dmem'][str(S.CAM_Z)]=65536
    with tempfile.TemporaryFile() as f:
        s=silicon.SiliconMachine(c,env={'ZETA_CLK':'1'},stderr=f);frames=[]
        try:
            for pad in [0,0,0,0,16,17,17,24]:
                s.frame(pad)
                frames.append(s.framebuffer().copy())
        finally:s.close()
        f.seek(0);ticks=[int(x.split()[1]) for x in f.read().decode().splitlines() if x.startswith('CLK ')]
    assert len(ticks)==8
    shots.append((ticks,frames))
    Image.fromarray(frames[-1]).save(dest.with_suffix('.png'))
for i in range(4,8):
    a,b=shots
    print(i,a[0][i],b[0][i],int((a[1][i]!=b[1][i]).any(2).sum()))
