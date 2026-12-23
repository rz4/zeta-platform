"""Export eight resident poses directly from RTL framebuffers. Skip the boot by seeding FAR."""
from pathlib import Path
import numpy as np
from zeta import spec as S,asm,silicon,cabinet
from PIL import Image
import hashlib
k=Path(__file__).resolve().parent
c=asm.assemble(k/'Vesper.zol')
a=cabinet.VirtualMachine(c)
n=len((k/'pads.txt').read_text().split())-12
a.vm.far.update({int(i)-1024:x for i,x in c['cram'].items() if int(i)>=1024 and x})
a.vm.dmem[16]=n
s=silicon.SiliconMachine(c,state=a.pack())
images=[]
try:
    for i in range(8):
        s.frame(32)
        raw=s.framebuffer()
        print(i,hashlib.sha256(raw.tobytes()+s.audio().tobytes()).hexdigest(),flush=True)
        images.append(Image.fromarray(raw.copy()))
finally:s.close()
images[2].save(k/'Vesper.png')
images[0].save(k/'Vesper.gif',save_all=True,append_images=images[1:],loop=0,duration=[70,60,70,70,60,70,70,60],disposal=2)
