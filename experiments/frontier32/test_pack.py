from pathlib import Path
from tempfile import TemporaryDirectory
import pack32 as p
from zeta import spec as S
with TemporaryDirectory() as tmp:
    f=Path(tmp)/'edge.obj'
    f.write_text('v 0 0 0 1 0 0\nv 0 1 0 0 1 0\nv 1 0 0 0 0 1\nf -3 -2 -1\n')
    pages,o,ids,t=p.layout(*p.load(f))
    assert pages[0][10:13]==[0xff0000,0xff00,0xff] and o[0][5]==S.OBJ_GOURAUD
    f.write_text('v 0 0 0\nv 0 1 0\nv 1 0 0\n'+'f 1 2 3\n'*65000)
    pages,o,ids,t=p.layout(*p.load(f),True)
    assert len(pages)==129 and [a[0] for a in o]==[0xa77f0000,0xa702007f]
    assert ids==list(range(1,65001))
    p.build(f,Path(tmp)/'long',True)
    print('PASS vertex colours, 127+2 page split and assembly')
