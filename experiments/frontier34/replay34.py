"""Replay one contiguous segment on a trace34 copy. Do not join across restores.
cart (.zc/.zol/.zbin), pads.txt (one frame per line), OUT.trace, optional initial .zss."""
import sys,hashlib
from pathlib import Path
import numpy as np
from zeta import cabinet,silicon,spec as S
path,pads,out=map(Path,sys.argv[1:4])
if 'Z34_TRACE' not in (silicon.SIL/'zeta_top.v').read_text():
    raise SystemExit('Use the instrumented checkout on PYTHONPATH.')
if path.suffix=='.zbin':
    w=np.frombuffer(path.read_bytes(),dtype='<u4')
    i=S.IMEM_WORDS;j=i+S.DMEM_WORDS
    assert j<=len(w)<=j+S.CRAM_WORDS
    def sparse(a):return {str(k):int(x) for k,x in enumerate(a) if x}
    cart=dict(name=path.stem,imem=w[:i].tolist(),dmem=sparse(w[i:j]),cram=sparse(w[j:]),sd={})
else:cart=cabinet.load_cart(path)
state=Path(sys.argv[4]).read_bytes() if len(sys.argv)>4 else None
with out.open('xb') as log:
    s=silicon.SiliconMachine(cart,state=state,env={'ZETA_CLK':'1'},stderr=log)
    try:
        for i,line in enumerate(pads.read_text().splitlines()):
            p=[int(t,0) for t in line.split()]
            assert 1<=len(p)<=4 and all(0<=x<=65535 for x in p)
            s.frame(*p)
            print(i,hashlib.sha256(s.framebuffer().tobytes()+s.audio().tobytes()).hexdigest(),flush=True)
    finally:s.close()
