"""Offline A8 packer. Pose is (yaw,pitch,roll,ox,oy,oz,cx,cy,cz,cyaw,cpitch,croll).
Standard perspective, flat rigid geometry. Supply exact integer pose tuples.
"""
import numpy as np
from zeta import gpu, spec

ALL = 511

def bands(vertices, pose):
    pts, _ = gpu._verts(np.asarray(vertices, dtype=np.int64),len(vertices),*pose)
    if any(p is None for p in pts):
        return ALL
    ys=[p[1] for p in pts]
    # One pixel on each side of the projection for sample/edge rounding.
    first=max(0, (min(ys)-(1<<spec.SUB)) >> (spec.SUB+5))
    last=min(8, (max(ys)+(1<<spec.SUB)) >> (spec.SUB+5))
    return sum(1<<b for b in range(first,last+1))

def descriptor(slot,count,index):
    if not (0<=slot and 1<=count<=31 and slot+count<=16384 and 0<=index<32):
        raise ValueError('A8 descriptor range')
    return 0xA8000000 | count<<19 | index<<14 | slot

def encode(slot,pages,poses):
    return encode_groups(slot,pages,[[p] for p in poses])

def encode_groups(slot,pages,groups):
    """One conservative mask per group of exact states. Unknown states use slot zero."""
    groups=[list(g) for g in groups]
    if len(groups)>31 or any(not g or any(len(p)!=12 for p in g) for g in groups):
        raise ValueError('expected up to 31 nonempty groups of transforms')
    fallback=descriptor(slot,len(pages),0)
    select={tuple(p):descriptor(slot,len(pages),i) for i,g in enumerate(groups,1) for p in g}
    ram={}
    for j,(verts,faces) in enumerate(pages):
        if not (1<=len(verts)<=256 and 1<=len(faces)<=511):
            raise ValueError('counts')
        data=[]
        for v in verts:
            if len(v)!=3 or any(not -(1<<31)<=a<1<<31 for a in v):
                raise ValueError('vertex')
            data.extend(v)
        for a,b,c,col in faces:
            if min(a,b,c)<0 or max(a,b,c)>=len(verts) or not 0<=col<=0xffffff:
                raise ValueError('face')
            data.extend([a|(b<<10)|(c<<20),col])
        if len(data)>992:
            raise ValueError('payload overlaps pose headers')
        base=(slot+j)*1024
        for k,x in enumerate(data,1):
            ram[base+k]=int(x)&0xffffffff
        for k in range(32):
            mask=ALL
            if 1<=k<=len(groups):
                mask=0
                for pose in groups[k-1]:
                    mask |= bands(verts,pose)
            ram[base+((-k)&1023)]=len(verts)|(len(faces)<<9)|(mask<<18)
    return ram,lambda pose: select.get(tuple(pose),fallback)
