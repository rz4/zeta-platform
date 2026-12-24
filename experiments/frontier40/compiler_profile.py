"""Rank consecutive instruction sites using the first half only."""
import gzip,csv,sys
from collections import Counter
from pathlib import Path
frames=[]
with gzip.open(next((Path(__file__).resolve().parent/'fetch').glob('*.gz')),'rt') as f:
    for line in f:
        if line.startswith('#'):continue
        if line.startswith('F '):frames.append([]);continue
        frames[-1].extend(tuple(int(x,16) for x in token.split(':')) for token in line.split())
assert len(frames)==20 and sum(map(len,frames))==587194
def pairs(frame):
    return Counter((pc,a,b) for (pc,a),(q,b) in zip(frame,frame[1:]) if q==pc+1)
counts=list(map(pairs,frames))
train=sum(counts[:10],Counter())
test=sum(counts[10:],Counter())
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow('pc_decimal first_op_hex second_op_hex train_count heldout_count frame21139_count frames_present'.split())
for site,n in train.most_common(50):
    pc,a,b=site
    w.writerow([pc,f'{a:02x}',f'{b:02x}',n,test[site],counts[9][site],sum(site in c for c in counts)])
runs=[sum(1 for i,(p,_) in enumerate(f) if p==30265 and [q for q,_ in f[i:i+17]]==list(range(30265,30282))) for f in frames]
print('PC 30265..30281 consecutive runs per frame',*runs,file=sys.stderr)
print(sum(runs)*17,'of',sum(map(len,frames)),'dynamic instructions',file=sys.stderr)
