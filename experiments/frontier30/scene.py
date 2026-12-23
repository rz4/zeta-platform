"""Run with PYTHONPATH=. in the stage-two repo, using real Verilator."""
import copy, os, tempfile, hashlib
from pathlib import Path
import numpy as np
from zeta import asm, cabinet, silicon, spec
from subprocess import run

def check(ok, why):
    if not ok:
        raise ValueError(why)

# Each small page is mirrored by one face of a single ordinary DMEM mesh.
# Advertise all rows between both camera endpoints, including boundaries.
def mask(v):
    sy = []
    for x,y,z in v:
        depth = 262144 + z
        check(depth >= spec.ZNEAR, 'near crossing requires all bands')
        for dy in (-8192,8191):
            a = y + dy
            sy.append(2304 - (1 if a>=0 else -1)*(abs(a)*4096//depth))
    lo,hi = [max(0,min(8,a//512)) for a in (min(sy),max(sy))]
    return sum(1<<j for j in range(lo,hi+1))

def feed(plates):
    k=spec.OL_BASE
    data={k:5}
    ram={}
    def put(a,values):
        for j,v in enumerate(values):
            data[a+j]=v & 0xffffffff
    if plates:
        put(spec.PLATE_BASE,[1,32768,(93<<16)|128,(24<<16)|64,64])
        for i in range(64*24):
            ram[32768+i]=(4096<<16)|0x45c8
    points=[(-44032,24576,0),(0,24576,-2048),(0,-24576,1024),(-44032,-24576,256)]
    triangles=[(0,1,2),(0,2,3)]
    defs=[]
    for o in range(5):
        mb=128+32*o
        x=(o-2)*24576
        vs=[(u,v+o*2048,w+1024*o) for u,v,w in points]
        colors=[0xe03020+o*0x0800,0x2080d0+o*0x100400]
        put(mb,[4,2]+[a for v in vs for a in v]+
            [a for t,col in zip(triangles,colors) for a in (t[0]|t[1]<<10|t[2]<<20,col)])
        p=k+1+6*o
        put(p,[mb,x,0,262144,0,0])
        if o in (1,3):
            first=o*2
            defs.append((p,0xa7028000|first))
            for j,t in enumerate(triangles):
                verts=[vs[i] for i in t]
                payload=[a for v in verts for a in v]+[1<<10|2<<20,colors[j]]
                words=[3|(1<<9)|(mask(verts)<<18)]+payload
                for i,w in enumerate(words):
                    ram[(first+j)*1024+i]=w & 0xffffffff
    # One frame per input. CPU writes real camera Y, including both fallbacks.
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'window.zol'
        path.write_text('load 1\npush 10000\nsub\nstore '+str(spec.CAM_Y)+'\nhalt\n')
        oracle=asm.assemble(path)
    oracle['dmem']={str(a):v for a,v in data.items()}
    sample=copy.deepcopy(oracle)
    for p,word in defs:sample['dmem'][str(p)]=word
    ref=cabinet.VirtualMachine(oracle)
    boot=cabinet.VirtualMachine(sample)
    ref.vm.far.update(ram);boot.vm.far.update(ram)
    with tempfile.TemporaryFile() as log:
        sim=silicon.SiliconMachine(sample,state=boot.pack(),env={'ZETA_CLK':'1'},stderr=log)
        try:
            seen=set()
            for y in (0,-8191,-8192,1,8192,8193,-8192,0):
                ref.frame(y+10000);sim.frame(y+10000)
                np.testing.assert_array_equal(ref.framebuffer(),sim.framebuffer())
                np.testing.assert_array_equal(ref.audio(),sim.audio())
                seen.add(ref.framebuffer().tobytes())
            check(len(seen)>=3,'camera did not move the image')
        finally:sim.close()
        log.seek(0)
        clocks=[int(l.split()[1]) for l in log.read().decode().splitlines() if l.startswith('CLK ')]
        check(len(clocks)==8,'meter failed')
        print('plates',plates,'clocks',clocks,'worst',max(clocks))
feed(False)
feed(True)
