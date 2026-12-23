"""Compare replay output from two checkout roots."""
import sys,statistics as st
from pathlib import Path
def rows(f):
    if f.suffix=='.csv':
        return [(int(i),int(n),h) for i,n,h in (l.split(',') for l in f.read_text().splitlines())]
    return [((int(i),int(p)),int(n),h) for i,p,n,h,k in (l.split() for l in f.read_text().splitlines() if l and l[0].isdigit())]
def compare(a,b):
    x,y=rows(a),rows(b)
    assert x and len(x)==len(y)
    for (i,n,h),(j,m,k) in zip(x,y):
        if (i,h)!=(j,k):raise SystemExit(f'Mismatch {a.name} {i} / {b.name} {j}')
    print(a.name,b.name,len(x),'matched')
    for r in (x,y):
        c=sorted(n for _,n,_ in r)
        print('mean',round(st.mean(c)),'median',st.median(c),'p95',c[(95*len(c)-1)//100],'max',max(c),'over',sum(n>864000 for n in c))
if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
