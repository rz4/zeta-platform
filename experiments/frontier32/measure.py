"""Compare identical cold boots by running from each checkout. No snapshots."""
import sys,tempfile,hashlib,os
from pathlib import Path
from zeta import asm, silicon, spec
import numpy as np
from PIL import Image
p=Path(sys.argv[1])
if p.suffix=='.zbin':
    # Decode the file directly, without assembling the source or using a snapshot.
    w=np.frombuffer(p.read_bytes(),dtype='<u4')
    i=spec.IMEM_WORDS; j=i+spec.DMEM_WORDS
    if not j<=len(w)<=j+spec.CRAM_WORDS:raise ValueError('Invalid cart length')
    def sparse(words):return {str(k):int(n) for k,n in enumerate(words) if n}
    c=dict(name=p.stem,imem=w[:i].tolist(),dmem=sparse(w[i:j]),cram=sparse(w[j:]),sd={})
else:c=asm.assemble(p)
frames=int(sys.argv[2])
if frames<1 or len(sys.argv)!=frames+3: raise SystemExit("Supply one pad per frame")
with tempfile.TemporaryFile() as log:
    assert 'ZETA_STATE' not in os.environ
    s=silicon.SiliconMachine(c,env={'ZETA_CLK':'1'},stderr=log)
    try:
        for i in range(frames):
            pad=int(sys.argv[i+3])
            s.frame(pad)
            rgb=s.framebuffer()
            v=hashlib.sha256(rgb.tobytes()+s.audio().tobytes()).hexdigest()
            log.seek(0); row=[l for l in log.read().decode().splitlines() if l.startswith('CLK ')]
            print(i,pad,row[-1].split()[1],v,len(np.unique(rgb.reshape(-1,3),axis=0)),flush=True)
            if i==frames-1:Image.fromarray(rgb).save(p.with_suffix('.png'))
    finally:s.close()
