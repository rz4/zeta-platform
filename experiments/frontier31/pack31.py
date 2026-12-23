"""Triangulated OBJ to self-loading A7 cartridge. Use at the Zeta repo root."""
import argparse,struct
from pathlib import Path
import numpy as np
from zeta import spec as S, asm
M=0xffffffff
def read(path):
    V=[]; F=[]
    for n,line in enumerate(path.read_text().splitlines(),1):
        t=line.partition('#')[0].split()
        if not t: continue
        if t[0]=='v':
            if len(t)<4: raise ValueError(n)
            V.append(tuple(map(float,t[1:4])))
        if t[0]=='f':
            if len(t)!=4:raise ValueError(f'Triangulate first (line {n})')
            tri=[int(s.split('/')[0]) for s in t[1:]]
            if any(not i or abs(i)>len(V) for i in tri):raise ValueError(n)
            F.append(tuple(i-1 if i>0 else len(V)+i for i in tri))
    if not F or len(F)>65535:raise ValueError('expected 1..65535 faces')
    v=np.array(V);v-=(v.min(0)+v.max(0))/2
    r=np.linalg.norm(v,axis=1).max()
    if not np.isfinite(r) or r==0:raise ValueError('invalid bounds')
    return np.rint(v*(106496/r)).astype(np.int64),np.array(F)
def layout(v,f,ordered):
    pts=v[f];cent=pts.mean(1)
    normals=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
    light=np.abs(normals @ np.array([.48,.68,-.55]))/np.maximum(1,np.linalg.norm(normals,axis=1))
    colors=np.clip(np.array([27,22,60])+light[:,None]*np.array([219,151,65]),0,255).astype(int)
    def fits(g):
        nv=len(np.unique(f[g]))
        return nv<=256 and 3*nv+2*len(g)<=1023
    def split(g):
        if fits(g):yield g;return
        if len(g)<2:raise ValueError('invalid triangle')
        axis=np.argmax(np.ptp(cent[g],axis=0)*[1,2.75,1])
        g=g[np.argsort(cent[g,axis],kind='stable')]
        yield from split(g[:len(g)//2]);yield from split(g[len(g)//2:])
    if ordered:
        groups=[]; cur=[]; ids=set()
        for j,face in enumerate(f):
            size=len(ids.union(face))
            if size>256 or 3*size+2*(len(cur)+1)>1023:
                groups.append(np.array(cur));cur=[];ids=set()
            cur.append(j);ids.update(face)
        groups.append(np.array(cur))
    else:groups=list(split(np.arange(len(f))))
    if len(groups)>127: raise ValueError('exceeds one A7 descriptor, split the asset')
    pages=[];order=[]
    for group in groups:
        idx=np.sort(group)
        ids,loc=np.unique(f[idx],return_inverse=True)
        verts=v[ids];depth=verts[:,2]+262144
        y=144-256*verts[:,1]/depth
        lo=max(0,int((y.min()-1)//32));hi=min(8,int((y.max()+1)//32))
        mask=sum(1<<i for i in range(lo,hi+1))
        page=[len(ids)|(len(idx)<<9)|(mask<<18)]+list(map(int,verts.ravel()))
        for (a,b,c),k in zip(loc.reshape(-1,3),idx):
            r,g,b8=map(int,colors[k])
            page.extend([int(a)|int(b)<<10|int(c)<<20,(r<<16)|(g<<8)|b8])
            order.append(int(k)+1)
        assert len(page)<=1024
        pages.append(page+[0]*(1024-len(page)))
    assert sorted(order)==list(range(1,len(f)+1))
    return pages,order
def write_binary(cart,path):
    def dense(key,n):
        a=[0]*n
        for k,val in cart[key].items():a[int(k)]=val
        return a
    words=cart['imem']+[0]*(S.IMEM_WORDS-len(cart['imem']))+dense('dmem',S.DMEM_WORDS)+dense('cram',1+max(map(int,cart['cram'])))
    path.write_bytes(struct.pack('<%dI'%len(words),*words))
def emit(pages,path,cull=False):
    n=len(pages);moves=(n+3)//4
    data=sum(pages,[])+[0]*(4096*moves-1024*n)
    lines=[]
    for i in range(0,len(data),16):lines.append(f'.cram {1024+i} '+' '.join(str(x&M) for x in data[i:i+16]))
    ob=S.OL_BASE+1
    lines.extend([f'.data {ob} {0xa7000000|(n<<16)} 0 0 262144 0 {int(cull)}',f'.data {S.CLEAR_SET} 0x101329'])
    def e(*a):lines.extend(a)
    def put(addr,w):e(f'push {w}',f'store {addr}')
    e('load 16',f'push {moves}','lt','jz gap','load 16','shl 12','addk 1024',f'store {S.DMA_SRC}')
    put(S.DMA_DST,1024);put(S.DMA_LEN,4096);put(S.DMA_GO,1)
    e('load 16','shl 12',f'store {S.FAR_ADDR}')
    put(S.FAR_DMEM,1024);put(S.FAR_LEN,4096);put(S.FAR_GO,S.FAR_STORE)
    e('jmp wait','gap:','load 16',f'push {moves}','eq','jz draw','wait:','load 16','addk 1','store 16','halt','draw:')
    put(S.OL_BASE,1)
    for bit,addr,step,bound in [(1,S.CAM_PITCH,1,48),(2,S.CAM_PITCH,-1,48),(4,S.CAM_YAW,-1,40),(8,S.CAM_YAW,1,40),(16,S.CAM_Z,2048,65536),(32,S.CAM_Z,-2048,65536),(256,ob+4,-4,0),(512,ob+4,4,0)]:
        e('load 1',f'push {bit}','and',f'jz next{bit}',f'load {addr}',f'addk {step}')
        if bound:e(f'maxi {-bound}',f'mini {bound}')
        else:e('push 1023','and')
        e(f'store {addr}',f'next{bit}:')
    e('load 1','push 64','and','jz end')
    for a in [S.CAM_PITCH,S.CAM_YAW,S.CAM_Z,ob+4]:put(a,0)
    e('end:','halt')
    path.write_text('\n'.join(lines)+'\n')
    write_binary(asm.assemble(path),path.with_suffix('.zbin'))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('obj',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--preserve-order',action='store_true')
    p.add_argument('--cull',action='store_true',help='only for consistently wound opaque surfaces')
    a=p.parse_args();v,f=read(a.obj);pages,order=layout(v,f,a.preserve_order)
    out=a.output.with_suffix('.zol')
    if out.resolve()==a.obj.resolve():raise ValueError('choose a separate output')
    emit(pages,out,a.cull);out.with_suffix('.ids').write_text('\n'.join(map(str,order))+'\n')
    print(len(f),'faces',len(pages),'pages',(len(pages)+3)//4,'transfer frames')
