"""Compare the same view and program across three texture policies."""
import sys,numpy as np
from compare import run,asm,Path
def render(mode):
    c=asm.assemble(Path('carts/witness/anchored.zol'))
    # Replace the last push 48 before LT by 0 or 48. Frame 0 is held fixed.
    assert c['imem'][-4]==0x01000030 and c['imem'][-2]==0x03003f95
    if mode!='anchor': c['imem'][-4]=0x01000000
    if mode=='pixel':
        for i in range(c['dmem']['14084']):
            c['dmem'][str(14090+6*i)]&=~16
    raw,_,cost=run(sys.argv[1],c,[0],None)
    return np.frombuffer(raw[:320*288*3],dtype=np.uint8).reshape(-1,3).astype(int),cost[0]
previous=None
for mode in ['pixel','span','anchor']:
    img,cost=render(mode)
    if previous is None:base=previous=img
    diff=np.abs(img-base)
    print(mode,'clocks',cost,'changed_from_pixel',np.any(diff,axis=1).sum(),'changed_from_previous',np.any(img!=previous,axis=1).sum(),'max_channel_delta',diff.max(),flush=True)
    previous=img
