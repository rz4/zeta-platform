"""Run from the patched checkout with PYTHONPATH=. and the project simulator."""
from pathlib import Path
import tempfile, copy
from zeta import asm, cabinet, silicon, spec
from track30 import encode, descriptor
import numpy as np

def halves(values):
    return [(a&65535)|((b&65535)<<16) for a,b in zip(values[::2],values[1::2])]

def trial(grid=False):
    ol=spec.OL_BASE
    page=ol+1+6*int(grid)
    actor=ol+1+6*int(not grid)
    data={ol:2}
    def put(a,words):
        for i,v in enumerate(words): data[a+i]=v&0xffffffff
    put(page,[128,0,0,262144,0,0])
    put(actor,[3600,0,0,196608,0,spec.OBJ_CART])
    # Two pages of scenery, a single ordinary reference mesh.
    pages=[]
    xyz=[]
    faces=[]
    for j,y in enumerate((-52000,28000)):
        n=10 if grid else 1
        vs=[(-80000+160000*x//n,y+24000*h//n,0)
            for h in range(n+1) for x in range(n+1)]
        col=(0x4068f0,0xe89018)[j]
        tris=[]
        for h in range(n):
            for x in range(n):
                k=h*(n+1)+x
                tris.extend([(k,k+1,k+n+2,col),(k,k+n+2,k+n+1,col)])
        pages.append((vs,tris))
        offset=len(xyz)//3
        xyz.extend(v for pt in vs for v in pt)
        for a,b,c,color in tris:
            faces.extend([(offset+a)|((offset+b)<<10)|((offset+c)<<20),color])
    put(128,[len(xyz)//3,len(faces)//2]+xyz+faces)
    # Two four-vertex OBJ_CART poses. VSRC alternates under VM control.
    cram=[]
    for dx in (-4800,4800):
        cram+=halves([-9000,-14500,0,9000,-14500,0,dx+6000,14500,0,dx-6000,14500,0])
    cram += [1<<10|2<<20,2<<10|3<<20,0x03e07c00]
    put(3600,[4|(2<<16),0,12,14,0])
    poses=[(0,0,0,0,0,262144,0,0,(i-15)*1024,(i-15)&1023,
            (i//3-5)&1023,(i%5-2)&1023) for i in range(32)]
    far,select=encode(16,pages,poses[:31])
    assert select(poses[-1])==descriptor(16,2,0)
    program=[]
    for j,dest in enumerate([spec.CAM_Z,spec.CAM_YAW,spec.CAM_PITCH,spec.CAM_ROLL,3601,page]):
        base=3800+32*j
        program += ['load 1','addk '+str(base),'loadi','store '+str(dest)]
        put(base,[(*p[8:12],6*(i%2),128)[j] for i,p in enumerate(poses)])
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'motion.zol'
        f.write_text(chr(10).join(program+['halt','']))
        cart=asm.assemble(f)
    cart['cram']={str(k):v for k,v in enumerate(cram)}
    cart['dmem']={str(k):v for k,v in data.items()}
    # Require both independent objects and the two animation poses to be visible.
    def image(remove=None,alternate=False):
        c=copy.deepcopy(cart)
        if remove is not None: c['dmem'][str(remove+3)]=0xffff0000
        if alternate: c['dmem'][str(3800+4*32+15)]=0
        v=cabinet.VirtualMachine(c)
        v.frame(15)
        return v.framebuffer().copy()
    full=image()
    differences=[int(np.any(full!=v,axis=2).sum()) for v in
                 [image(actor),image(page),image(alternate=True)]]
    if min(differences)==0: raise ValueError(('invisible contribution',differences))
    print('grid',grid,'actor, scenery, pose changed pixels',differences)
    steps=[0,5,10,15,16,20,25,30,31] if grid else list(range(32))
    for control in (True,False):
        a=copy.deepcopy(cart)
        for i,p in enumerate(poses):
            a['dmem'][str(3960+i)]=descriptor(16,2,0) if control else select(p)
        boot=cabinet.VirtualMachine(a)
        boot.vm.far.update(far)
        ref=cabinet.VirtualMachine(cart)
        with tempfile.TemporaryFile() as log:
            sim=silicon.SiliconMachine(a,state=boot.pack(),env={'ZETA_CLK':'1'},stderr=log)
            try:
                for i in steps:
                    ref.frame(i)
                    sim.frame(i)
                    np.testing.assert_array_equal(ref.framebuffer(),sim.framebuffer(),err_msg=str(i))
                    np.testing.assert_array_equal(ref.audio(),sim.audio())
            finally:
                sim.close()
            log.seek(0)
            clocks=[int(l.split()[1]) for l in log.read().decode().splitlines() if l.startswith('CLK ')]
            if len(clocks)!=len(steps): raise RuntimeError('check clock meter')
            print('all bands' if control else 'track',clocks,'peak',max(clocks))
if __name__=='__main__':
    trial()
    trial(True)
