from zeta import asm,cabinet,silicon
from pathlib import Path
import numpy as np
for name,N in [('gourclip',1),('clip',12)]:
    c=asm.assemble(Path(__file__).with_name(name+'.zol'))
    a=cabinet.VirtualMachine(c)
    b=silicon.SiliconMachine(c)
    try:
        for i in range(N):
            a.frame(0);b.frame(0)
            np.testing.assert_array_equal(a.framebuffer(),b.framebuffer())
            np.testing.assert_array_equal(a.audio(),b.audio())
        print('PASS',name,N,flush=True)
    finally:b.close()
