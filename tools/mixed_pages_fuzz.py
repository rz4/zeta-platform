"""random mixed scenes: ordinary objects and paged models interleaved, against the law drawing the same models as ordinary meshes.
pages: 0..31 slots; masks all-nine or exact; camera y moves; colours distinct; overlaps and depth ties; optionally > 4,096 faces"""
import sys,tempfile,random,copy; sys.path.insert(0,'.')
from pathlib import Path
import numpy as np
from zeta import cabinet,silicon,spec,asm
M=0xffffffff
def go(seed):
    r=random.Random(seed); dm={}; ram={}; slot=[0]; at=[16]
    def put(a,w):
        for i,v in enumerate(w): dm[a+i]=v&M
    def alloc(n):
        a=at[0]; assert a+n<14000; at[0]+=n; return a
    def mesh(cols,rows,w,h):
        V=[(int((i/(cols-1)-.5)*w*65536)+r.randrange(-900,900),int((j/(rows-1)-.5)*h*65536)+r.randrange(-900,900),r.randrange(-9000,9000)) for j in range(rows) for i in range(cols)]
        F=[]
        for j in range(rows-1):
            for i in range(cols-1): a=j*cols+i; F+=[(a,a+1,a+cols+1),(a,a+cols+1,a+cols)]
        r.shuffle(F); return V,[(f,r.randrange(1<<24)) for f in F]
    kinds=[]
    for _ in range(r.choice((2,3,4))):
        V,F=mesh(r.randrange(3,16),r.randrange(3,16),r.uniform(.3,3),r.uniform(.3,3.4)); mb=alloc(2+3*len(V)+2*len(F)); put(mb,[len(V),len(F)]+[c for v in V for c in v]+[x for (a,b,c),k in F for x in (a|b<<10|c<<20,k)])
        n=r.choice((1,2,3,5)); s0=slot[0]; size=-(-len(F)//n); parts=[F[i:i+size] for i in range(0,len(F),size)]
        for P in parts:
            ids=sorted({i for f,_ in P for i in f}); ix={v:i for i,v in enumerate(ids)}; full=r.random()<.3
            ys=[]
            for i in ids:
                d=262144+V[i][2]
                for dy in (-8192,8191): ys.append(144-(V[i][1]+dy)*256/d)
            lo=max(0,min(8,int((min(ys)-2)//32))); hi=max(0,min(8,int((max(ys)+2)//32))); mask=511 if full else sum(1<<b for b in range(lo,hi+1))
            w=[len(ids)|len(P)<<9|mask<<18]+[c&M for i in ids for c in V[i]]+[x for (a,b,c),k in P for x in (ix[a]|ix[b]<<10|ix[c]<<20,k)]; assert len(w)<=1024
            for i,v in enumerate(w): ram[slot[0]*1024+i]=v
            slot[0]+=1
        kinds.append((mb,0xA7008000|len(parts)<<16|s0,len(F)))
    N=r.choice((3,8,20,40)); ordn=[];pag=[];faces=0;npag=0
    for _ in range(N):
        mb,p,n=r.choice(kinds); faces+=n; st=r.random()<.45; npag+=st
        o=[int(r.uniform(-2.2,2.2)*65536)&M,0 if st or r.random()<.5 else int(r.uniform(-1.5,1.5)*65536)&M,262144 if st or r.random()<.5 else int(r.uniform(3,8)*65536),0,r.choice((0,spec.OBJ_CULL))]
        ordn+=[mb]+o; pag+=[p if st else mb]+o
    with tempfile.TemporaryDirectory() as td:
        q=Path(td)/'m.zol'; q.write_text(f'load 1\npush 10000\nsub\nstore {spec.CAM_Y}\nhalt\n'); law=asm.assemble(q)
    chip=copy.deepcopy(law); law['dmem']={**{str(a):v for a,v in dm.items()},str(spec.OL_BASE):N,**{str(spec.OL_BASE+1+i):v for i,v in enumerate(ordn)}}; chip['dmem']={**{str(a):v for a,v in dm.items()},str(spec.OL_BASE):N,**{str(spec.OL_BASE+1+i):v for i,v in enumerate(pag)}}
    a=cabinet.VirtualMachine(law); b=cabinet.VirtualMachine(chip); a.vm.far.update(ram); b.vm.far.update(ram); s=silicon.SiliconMachine(chip,state=b.pack()); out=[]
    for y in (0,-8192,8191,9000): a.frame(y+10000); s.frame(y+10000); out.append(int((a.framebuffer()!=s.framebuffer()).any(2).sum()))
    s.close(); return out,N,npag,faces
bad=0;k=0;big=0
for seed in range(int(sys.argv[1]),int(sys.argv[1])+int(sys.argv[2])):
    try: o,N,np_,fa=go(seed)
    except AssertionError as e: continue
    k+=1; big+=fa>4096
    if any(o): bad+=1; print('seed',seed,'objects',N,'paged',np_,'faces',fa,'pixels differ',o,flush=True)
print('mixed scenes',k,'over 4096 faces',big,'that differ',bad)
