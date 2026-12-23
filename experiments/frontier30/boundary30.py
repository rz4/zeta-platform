"""Test REFUSAL of invalid counts and A7 last-word wrap using a DMEM oracle."""
import copy,tempfile
from pathlib import Path
import numpy as np
from zeta import asm,spec,cabinet,silicon
from track30 import descriptor
def compare(label,ptr,header,payload=None,valid=False):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'t.zol'
        p.write_text('halt\n')
        src=asm.assemble(p)
    def cart(mb,enabled):
        out=copy.deepcopy(src)
        words=[int(enabled),mb,0,0,262144,0,0]
        d={spec.OL_BASE+j:w for j,w in enumerate(words)}
        if valid:
            d.update({128+j:w for j,w in enumerate([255,129]+payload)})
        out['dmem']={str(i):a&0xffffffff for i,a in d.items()}
        return out
    ref=cabinet.VirtualMachine(cart(128,valid))
    sample=cart(ptr,True)
    boot=cabinet.VirtualMachine(sample)
    boot.vm.far.update({16384+j:w&0xffffffff for j,w in enumerate([header]+(payload or []))})
    sim=silicon.SiliconMachine(sample,state=boot.pack())
    try:
        ref.frame(0);sim.frame(0)
        np.testing.assert_array_equal(ref.framebuffer(),sim.framebuffer(),err_msg=label)
        np.testing.assert_array_equal(ref.audio(),sim.audio())
        if valid and not np.any(ref.framebuffer()): raise ValueError('blank sentinel')
        print('PASS',label)
    finally: sim.close()

for n,f in [(0,1),(257,1),(3,0),(256,113),(511,511)]:
    compare(f'A8 rejected {n}/{f}',descriptor(16,1,0),n|(f<<9)|(511<<18))
# Last triangle is the only non-degenerate one. Its colour is at logical address 1024.
body=[-16000,-16000,0,16000,-16000,0,0,16000,0]+[0]*(252*3+128*2)+[(1<<10)|(2<<20),0xe03050]
assert len(body)==1023
compare('A7 wrap',0xa7010010,255|(129<<9)|(511<<18),body,True)
