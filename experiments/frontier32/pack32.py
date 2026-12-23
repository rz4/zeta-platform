"""Triangulated OBJ with Kd, map_Kd, UV seams and optional vertex RGB."""
import argparse,struct
from itertools import groupby
from pathlib import Path
import numpy as np
from PIL import Image
from zeta import spec as S,asm
M=0xffffffff

def rgb(c):
    r,g,b=(round(255*max(0,min(1,x))) for x in c)
    return r<<16|g<<8|b

def parts(path):
    for l in path.read_text().splitlines():
        t=l.partition('#')[0].split()
        if t:yield t[0],t[1:]

def resource(path,name):
    p=(path.parent/name).resolve()
    if not p.is_relative_to(path.parent.resolve()):raise ValueError('Keep assets beneath the referencing folder')
    return p

def load(path):
    v=[];uv=[];colors=[];mats={None:[[1]*3,None]};mat=None;faces=[]
    def index(i,a):
        k=int(i)
        if k==0 or abs(k)>len(a):raise ValueError('Bad OBJ index')
        return k-1 if k>0 else len(a)+k
    for tag,t in parts(path):
        if tag=='mtllib':
            lib=resource(path,' '.join(t))
            for k,a in parts(lib):
                if k=='newmtl':mats[' '.join(a)]=m=[[1]*3,None]
                elif k=='Kd':m[0]=list(map(float,a[:3]))
                elif k=='map_Kd':m[1]=resource(lib,' '.join(a))
        if tag=='usemtl':mat=' '.join(t)
        if tag=='vt':uv.append(tuple(map(float,t[:2])))
        if tag=='v':
            v.append(list(map(float,t[:3])))
            colors.append(list(map(float,t[3:6])) if len(t)==6 else None)
        if tag=='f':
            if len(t)!=3:raise ValueError('Triangulate before export')
            kd,tex=mats[mat]; corners=[]
            for x in t:
                z=x.split('/');i=index(z[0],v);a=None
                if tex:
                    if colors[i] is not None:raise ValueError('Separate vertex colour and UV materials')
                    if len(z)<2 or not z[1]:raise ValueError('Missing vt')
                    u,w=uv[index(z[1],uv)]
                    if not(0<=u<=1 and 0<=w<=1):raise ValueError('Expected UV in [0,1]')
                    a=round(u*31)|(round((1-w)*31)<<8)
                corners.append((i,a))
            mode=S.OBJ_TEX|S.OBJ_TINT if tex else 0
            if not tex and any(colors[i] is not None for i,_ in corners):
                mode=S.OBJ_GOURAUD
                corners=[(i,rgb(np.array(colors[i] or [1]*3)*kd)) for i,_ in corners]
            faces.append(((mode,tex),corners,rgb(kd),len(faces)+1))
    if not 1<=len(faces)<=65535:raise ValueError('1..65535 faces')
    v=np.array(v);v-=(v.min(0)+v.max(0))/2
    r=np.linalg.norm(v,axis=1).max()
    if not np.isfinite(r) or r==0:raise ValueError('Invalid bounds')
    return np.rint(v*(106496/r)).astype(int),faces

def layout(v,faces,ordered=False,cull=False):
    pages=[];objects=[];ids=[];textures=[]
    for (mode,tex),run in groupby(faces,key=lambda f:f[0]):
        if tex and tex not in textures:textures.append(tex)
        flags=mode|int(cull)|((textures.index(tex)<<S.OBJ_PAGE_SHIFT) if tex else 0)
        group=list(run);start=len(pages)
        if not ordered:
            def split(g):
                if len(g)<=40:return g
                centers=v[[[i for i,a in f[1]] for f in g]].mean(1)
                axis=np.argmax(np.ptp(centers,axis=0)*[1,2.75,1])
                g=[g[i] for i in np.argsort(centers[:,axis],kind='stable')]
                return split(g[:len(g)//2])+split(g[len(g)//2:])
            group=split(group)
        ix={};body=[]
        def flush():
            words=[len(ix)|((len(body)//2)<<9)|(511<<18)]
            for i,a in ix:words.extend(map(int,v[i]))
            if mode:words.extend(a for i,a in ix)
            words.extend(body)
            assert len(words)<=1024 and len(ix)<=256
            pages.append(words+[0]*(1024-len(words)))
            ix.clear();body.clear()
        for _,corners,color,k in group:
            n=len(set(ix).union(corners))
            if n>256 or n*(4 if mode else 3)+len(body)+2>1023:flush()
            a,b,c=[ix.setdefault(p,len(ix)) for p in corners]
            body.extend([a|(b<<10)|(c<<20),color]);ids.append(k)
        flush()
        for i in range(start,len(pages),127):
            objects.append([0xa7000000|(min(127,len(pages)-i)<<16)|i,0,0,262144,0,flags])
    if len(textures)>9:raise ValueError('Maximum nine texture images')
    if len(objects)>S.OL_MAX:raise ValueError('Too many runs, group materials in the OBJ')
    assert sorted(ids)==list(range(1,len(faces)+1))
    return pages,objects,ids,textures

def mip(p):
    with Image.open(p) as im:im=im.convert('RGB')
    w=[]
    for size in (32,16,8,4):
        x=np.array(im.resize((size,size),Image.Resampling.BOX),dtype=np.uint32).reshape(-1,3)>>3
        c=(x[:,0]<<10)|(x[:,1]<<5)|x[:,2]
        w.extend(map(int,c[::2]|(c[1::2]<<16)))
    return w
def write_binary(cart,path):
    def dense(key,n):
        a=[0]*n
        for k,val in cart[key].items():a[int(k)]=val
        return a
    words=cart['imem']+[0]*(S.IMEM_WORDS-len(cart['imem']))+dense('dmem',S.DMEM_WORDS)+dense('cram',1+max(map(int,cart['cram'])))
    path.write_bytes(struct.pack('<%dI'%len(words),*words))

def actor():
    # Two pointed wings, a faceted core and a suspended bright shard.
    verts=[];faces=[];colors=[]
    def jewel(x,y,z,w,h,d,palette):
        k=len(verts)
        verts.extend([(x+w,y,z),(x,y,z+d),(x-w,y,z),(x,y,z-d),(x,y+h,z),(x,y-h,z)])
        for a in range(4):
            for b in range(2):
                faces.append((k+a)|((k+(a+1)%4)<<10)|((k+4+b)<<20))
                colors.append(palette[(a+b)%len(palette)])
    gold=[0x7fc7,0x7e20,0x6223,0x7fff]
    jewel(0,0,0,370,620,350,[0x7c69,0x64b4,0x3489,0x7f99])
    for side in (-1,1):jewel(610*side,170,0,410,170,180,gold)
    jewel(0,-780,0,110,200,120,gold)
    h=[x&65535 for p in verts for x in p]
    def pair(h):return [a|(b<<16) for a,b in zip(h[::2],h[1::2])]
    vs=pair(h)
    return vs+faces+pair(colors),[len(verts)|(len(faces)<<16),0,len(vs),len(vs)+len(faces),4]

def build(src,dst,ordered=False,cull=False,add_actor=False,depth=262144,exact_texture=False):
    pages,objs,ids,tex=layout(*load(src),ordered,cull)
    # TEX_ANCHOR is global. Opt out for the original per-pixel sampler.
    fast=False
    for obj in objs:
        obj[3]=depth
        if not exact_texture and obj[5]&S.OBJ_TEX and not obj[5]&(S.OBJ_WRAP|S.OBJ_JOIN):
            obj[5]|=S.OBJ_LODSPAN
            fast=True
    n=len(pages);moves=(n+3)//4;lines=[]
    if moves*4096+1024>S.CRAM_WORDS:raise ValueError('Cart too large')
    def put(tag,at,w):
        for j in range(0,len(w),16):lines.append(f'{tag} {at+j} '+' '.join(str(int(x)&M) for x in w[j:j+16]))
    for i,p in enumerate(pages):put('.cram',1024+i*1024,p)
    if n%4:put('.cram',1024+moves*4096-1,[0])
    for i,t in enumerate(tex):put('.data',5200+680*i,mip(t))
    if add_actor:
        w,h=actor();put('.cram',0,w);put('.data',64,h)
        objs.append([64,0,0,depth-72000,0,S.OBJ_CART])
    if len(objs)>S.OL_MAX:raise ValueError('Actor needs one additional object')
    ob=S.OL_BASE+1
    for i,obj in enumerate(objs):put('.data',ob+6*i,obj)
    if fast:put('.data',S.TEX_ANCHOR,[1])
    put('.data',S.CLEAR_SET,[0x101429])
    def e(*a):lines.extend(a)
    def store(a,v):e(f'push {v}',f'store {a}')
    for i in range(len(tex)):
        e('load 17',f'push {i}','eq',f'jz tx{i}')
        store(S.TEX_PAGE,i);store(S.TEX_SRC,5200+680*i);store(17,i+1)
        e('halt',f'tx{i}:')
    store(S.TEX_SRC,0)
    e('load 16',f'push {moves}','lt','jz gap','load 16','shl 12','addk 1024',f'store {S.DMA_SRC}')
    store(S.DMA_DST,1024);store(S.DMA_LEN,4096);store(S.DMA_GO,1)
    e('load 16','shl 12',f'store {S.FAR_ADDR}')
    store(S.FAR_DMEM,1024);store(S.FAR_LEN,4096);store(S.FAR_GO,S.FAR_STORE)
    e('jmp wait','gap:','load 16',f'push {moves}','eq','jz draw','wait:','load 16','addk 1','store 16','halt','draw:')
    store(S.OL_BASE,len(objs))
    if add_actor:
        a=ob+6*(len(objs)-1)+4
        e(f'load {a}','addk 7','push 1023','and',f'store {a}')
    for bit,a,step,bound in [(1,S.CAM_PITCH,2,48),(2,S.CAM_PITCH,-2,48),(4,S.CAM_YAW,-2,48),(8,S.CAM_YAW,2,48),(16,S.CAM_Z,3072,65536),(32,S.CAM_Z,-3072,65536),(256,S.CAM_X,-3072,65536),(512,S.CAM_X,3072,65536)]:
        e('load 1',f'push {bit}','and',f'jz next{bit}',f'load {a}',f'addk {step}',f'maxi {-bound}',f'mini {bound}',f'store {a}',f'next{bit}:')
    e('load 1','push 64','and','jz end')
    for a in [S.CAM_PITCH,S.CAM_YAW,S.CAM_Z,S.CAM_X]:store(a,0)
    e('end:','halt')
    out=dst.with_suffix('.zol')
    if src.resolve()==out.resolve():raise ValueError('Separate output required')
    out.write_text('\n'.join(lines)+'\n')
    write_binary(asm.assemble(out),out.with_suffix('.zbin'))
    out.with_suffix('.ids').write_text('\n'.join(map(str,ids))+'\n')
    print(len(ids),'triangles',n,'pages',len(objs),'objects',len(tex),'textures',moves+len(tex)+1,'startup frames')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('obj',type=Path);p.add_argument('output',type=Path)
    for flag in ('preserve-order','cull','actor','exact-texture'):p.add_argument('--'+flag,action='store_true')
    a=p.parse_args();build(a.obj,a.output,a.preserve_order,a.cull,a.actor,exact_texture=a.exact_texture)
