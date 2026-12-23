"""Conservative static A7 page candidates. Inputs are packed fixed-point coordinates."""
import json,sys,hashlib,struct
from pathlib import Path
from zeta import spec as S
import pack32

def triple(v):
    if not isinstance(v,list) or len(v)!=3 or any(type(n)!=int or not -2**31<=n<2**31 for n in v):
        raise ValueError('Expected three signed 32-bit integers')
    return v

def bounds(page,offset):
    n=page[0]&511
    if not 1<=n<=256:raise ValueError('Invalid vertex count')
    return [(min(page[1+i:1+3*n:3])+offset[i],max(page[1+i:1+3*n:3])+offset[i]) for i in range(3)]

def overflow(box):
    return any(l<-(1<<31) or h>=(1<<31) for l,h in box)

def rotate(a,b,r):
    s=S.SIN_Q14[r&1023];c=S.SIN_Q14[(r+256)&1023]
    def interval(u,v):
        t=[(i*u+j*v)>>14 for i in a for j in b]
        return min(t),max(t)
    return interval(c,-s),interval(s,c)

def possible(world,lo,hi,turn):
    box=[(l-hi[i],h-lo[i]) for i,(l,h) in enumerate(world)]
    if overflow(world) or overflow(box):return True
    for (i,j),r in zip(((0,2),(1,2),(0,1)),turn):
        box[i],box[j]=rotate(box[i],box[j],-r)
        if overflow(box):return True
    x,y,(near,far)=box
    if far<S.ZNEAR:return False
    if near<S.ZNEAR:return True
    for (l,h),half in [(x,S.W//2),(y,S.H//2)]:
        if max(abs(l),abs(h))*S.FOCAL >= (S.GUARD-half-2)*near:return True
    for (l,h),half in [(x,S.W//2),(y,S.H//2)]:
        if max(l,-h)*S.FOCAL > (half+2)*far:return False
    return True

def build(src,doc):
    if set(doc)!={'offset','ordered','cells'} or type(doc['ordered'])!=bool:raise ValueError('Unsupported scene settings')
    offset=triple(doc['offset'])
    pages,_,_,_=pack32.layout(*pack32.load(src),ordered=doc['ordered'])
    boxes=[bounds(p,offset) for p in pages]
    digest=hashlib.sha256()
    for p in pages:digest.update(struct.pack('<1024I',*(w&0xffffffff for w in p)))
    result=dict(pages_sha256=digest.hexdigest(),offset=offset,ordered=doc['ordered'],page_count=len(pages),cells={})
    for name,cell in doc['cells'].items():
        if set(cell)!={'lo','hi','turns'}:raise ValueError(name)
        lo,hi=map(triple,(cell['lo'],cell['hi']))
        turns=[triple(a) for a in cell['turns']]
        if not turns or any(l>h for l,h in zip(lo,hi)):raise ValueError(name)
        keep=[i for i,b in enumerate(boxes) if any(possible(b,lo,hi,t) for t in turns)]
        result['cells'][name]=dict(cell,keep=keep)
    return result

def lookup(manifest,cell,pos,turn,*,digest,offset,count,standard_view):
    full=range(count)
    c=manifest['cells'].get(cell)
    if (not standard_view or not c or digest!=manifest['pages_sha256'] or count!=manifest['page_count']
        or offset!=manifest['offset'] or list(turn) not in c['turns'] or len(pos)!=3
        or any(not l<=p<=h for l,p,h in zip(c['lo'],pos,c['hi']))):return list(full)
    return c['keep'][:]

if __name__=='__main__':
    print(json.dumps(build(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text())),indent=2))
