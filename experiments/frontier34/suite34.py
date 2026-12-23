"""Run unmodified repo carts to compare all clocks, video and audio. Optional trace spans."""
import os,sys,tempfile,hashlib
from pathlib import Path
from zeta import asm,silicon
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
for name,seq in [('examples/hall',[0,1,9,16,8,0]),('witness/anchored',[0]),('witness/lodspan',[0]),('witness/tex',[1]),('witness/nearclip',[0]),('witness/gourclip',[0])]:
    if len(sys.argv)>2 and name not in sys.argv[2:]:continue
    src=Path('carts')/(name+'.zol')
    with (out/(src.stem+'.trace')).open('wb') as f:
        s=silicon.SiliconMachine(asm.assemble(src),env={'ZETA_CLK':'1'},stderr=f)
        dig=[]
        try:
            for pad in seq:
                s.frame(pad)
                dig.append(hashlib.sha256(s.framebuffer().tobytes()+s.audio().tobytes()).hexdigest())
        finally:s.close()
    times=[int(l.split()[1]) for l in (out/(src.stem+'.trace')).read_text().splitlines() if l.startswith('CLK ')]
    assert len(times)==len(seq)
    for i,(clk,d) in enumerate(zip(times,dig)):print(src.stem,i,clk,d,flush=True)
