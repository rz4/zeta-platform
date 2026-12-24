"""Static IMEM experiments. No original cart or code is rewritten in place."""
import csv, gzip, itertools,sys
from collections import Counter
from pathlib import Path
def read(path):
    frames=[]
    with (gzip.open(path,'rt') if str(path).endswith('.gz') else open(path)) as f:
        for l in f:
            if l.startswith('F '):frames.append([])
            elif l.strip() and not l.startswith('#'):
                frames[-1].extend(tuple(int(x,16) for x in token.split(':')) for token in l.split())
    if len(frames)<2 or not all(f and f[0][0]==0 for f in frames):raise ValueError('Need >=2 complete frames beginning at PC 0')
    return frames
def misses(lines,rot=0):
    tags=[-1]*128
    sets=[(l+rot*(l>>7))&127 for l in range(4096)]
    result=[]
    for frame in lines:
        m=0
        for l in frame:
            i=sets[l]
            if tags[i]!=l:tags[i]=l;m+=1
        result.append(m)
    return result
def score(m):return (sum(m),max(m))
def place(words,cut,pad):
    """Relocate a closed, flat, statically linked image. No VPM, overlay or self-inspection."""
    if not (0<cut<len(words) and words[cut-1]>>24 in (0,48,51) and pad>=0 and len(words)+pad<=32768):
        raise ValueError('Unsafe cut or image size')
    def dest(target):
        if not 0<=target<len(words): raise ValueError('external jump target')
        return target+pad*(target>=cut)
    result=[]
    for i,w in enumerate(words):
        if i==cut:result.extend([0]*pad)
        if w>>24 in (48,49,50,52,53,54):w=(w&0xff000000)|dest(w&0xffffff)
        result.append(w)
    return result
def analyze(path,out):
    frames=read(path);n=len(frames)//2
    # Keep PC within a line for cuts that split the line. Compress only
    # where the relocated PC cannot change a set transition.
    train=frames[:n]; seen=Counter(p+1 for f in train for p,op in f if op in (48,51))
    top=max(p for f in train for p,_ in f)
    if top>=32768:raise ValueError('resident PCs only')
    def lines(fs,cut=32768,pad=0):
        return [[x for x,_ in itertools.groupby((p+pad*(p>=cut))>>3 for p,o in f)] for f in fs]
    orig=lines(frames);base=misses(orig)
    sweep=[misses(orig[:n],k) for k in range(128)]
    rot=min(range(128),key=lambda k:score(sweep[k]))
    with (out/'index.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['stride','train_misses','train_worst'])
        for k,m in enumerate(sweep):w.writerow([k,*score(m)])
    # Split each candidate cut once. Only whole-line pads are swept.
    best=(score(base[:n]),0,32768)
    for cut,_ in seen.most_common(24):
        if cut>=top:continue
        grouped=[[k for k,_ in itertools.groupby((p>>3,p>=cut) for p,o in f)] for f in train]
        for gap in range(1,min(24,(32767-top)//8)+1):
            m=misses([[l+gap*side for l,side in f] for f in grouped])
            best=min(best,(score(m),gap*8,cut))
    _,pad,cut=best
    if max(p for f in frames for p,o in f)+pad>=32768:raise ValueError('held-out image would overflow')
    alt=misses(lines(frames,cut,pad));skew=misses(orig,rot)
    print('Training frames',n,'chosen stride',rot,'insert before PC',cut,'padding words',pad)
    for key,m in [('baseline',base),('rotated',skew),('padding',alt)]:
        print(key,'train',sum(m[:n]),'test',sum(m[n:]),'total',sum(m),'worst',max(m))
    with (out/'instructions.csv').open('w') as f:
        w=csv.writer(f);w.writerow('offset steps load loadi sinq storei two_pop_branches adjacent_load baseline skew gap'.split())
        for i,frame in enumerate(frames):
            c=Counter(o for p,o in frame)
            w.writerow([i,len(frame),c[2],c[4],c[10],c[5],c[52]+c[53],sum(a[1]==b[1]==2 for a,b in zip(frame,frame[1:])),base[i],skew[i],alt[i]])
    with gzip.open(out/'shifted.gz','wt') as f:
        for frame in frames:
            f.write('F 0\n'+' '.join(f'{p+pad*(p>=cut):x}:{o:x}' for p,o in frame)+'\n')
if __name__=='__main__':
    dest=Path(sys.argv[2]);dest.mkdir(exist_ok=True,parents=True)
    analyze(sys.argv[1],dest)
