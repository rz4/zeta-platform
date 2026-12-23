from pathlib import Path
from zeta import silicon,asm,spec
import numpy as np,sys,hashlib
k=Path(__file__).parent
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
w=np.frombuffer((k/'CourtFast.zbin').read_bytes(),dtype='<u4')
i=spec.IMEM_WORDS;j=i+spec.DMEM_WORDS
def sparse(words):return {str(n):int(x) for n,x in enumerate(words) if x}
court=dict(name='CourtFast',imem=w[:i].tolist(),dmem=sparse(w[i:j]),cram=sparse(w[j:]),sd={})
for name,cart,pads in [('layers',asm.assemble(k/'layers.zol'),[0]),('CourtFast',court,[0,0,0,0,0,1,8,16])]:
    with (dest/(name+'.trace')).open('wb') as log:
        m=silicon.SiliconMachine(cart,stderr=log,env={'ZETA_CLK':'1'})
        try:
            for n,pad in enumerate(pads):
                m.frame(pad)
                print(name,n,hashlib.sha256(m.framebuffer().tobytes()+m.audio().tobytes()).hexdigest(),flush=True)
        finally:m.close()
    print(name,[l.split()[1] for l in (dest/(name+'.trace')).open() if l.startswith('CLK ')])
