import random,json,itertools
import numpy as np
from pathlib import Path
from zeta import gpu,spec as S
import cells,pack32
k=Path(__file__).parent
src=k/'Court.obj'
doc=json.loads((k/'cells.json').read_text())
m=cells.build(src,doc)
pages=pack32.layout(*pack32.load(src))[0]
offset=doc['offset']
rng=random.Random(35)
tested=skipped=0
def check(page,lo,hi,turn,pos):
    global tested,skipped
    tested+=1
    if cells.possible(cells.bounds(page,offset),lo,hi,turn):return
    skipped+=1
    n=page[0]&511
    verts=np.array(page[1:1+n*3],dtype=np.int64).reshape(-1,3)
    pts,vws=gpu._verts(verts,n,0,0,0,*offset,*pos,*turn)
    if all(v[2]<S.ZNEAR for v in vws):return
    assert all(p is not None for p in pts)
    assert any(max(p[j] for p in pts)<0 or min(p[j] for p in pts)>=(dim<<S.SUB) for j,dim in enumerate((S.W,S.H)))
opts=dict(digest=m['pages_sha256'],offset=offset,count=len(pages),standard_view=True)
for name,c in m['cells'].items():
    lo,hi=c['lo'],c['hi']
    print(name,len(c['keep']),'of',len(pages),c['keep'])
    for turn in c['turns']:
        for pos in itertools.product(*zip(lo,hi)):
            for p in pages:check(p,lo,hi,turn,pos)
        assert cells.lookup(m,name,lo,turn,**opts)==c['keep']
    for key,val in [('digest','bad'),('standard_view',False),('offset',[1,1,1])]:
        assert cells.lookup(m,name,lo,turn,**(opts|{key:val}))==list(range(len(pages)))
    assert cells.lookup(m,name,lo,[0,1,2],**opts)==list(range(len(pages)))
    assert cells.lookup(m,name,[hi[0]+1,*lo[1:]],turn,**opts)==list(range(len(pages)))
for _ in range(5000):
    lo=[rng.randrange(-400000,400000) for i in range(3)]
    hi=[x+rng.randrange(32768) for x in lo]
    pos=[rng.randint(a,b) for a,b in zip(lo,hi)]
    check(rng.choice(pages),lo,hi,[rng.randrange(1024) for i in range(3)],pos)
assert cells.possible([(2**31,)*2]*3,[0]*3,[0]*3,[0]*3)
assert cells.possible([(50000,60000),(0,1),(1,S.ZNEAR)],[0]*3,[0]*3,[0]*3)
print(tested,'page poses,',skipped,'exclusions checked, PASS')
