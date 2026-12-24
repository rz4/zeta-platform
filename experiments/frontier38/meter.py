"""Read a full Pocket tape dump. Indices are local to the recorded pad stream."""
from pathlib import Path
import struct,sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent/'base'))
from zeta import tape
def read(blob,words=32768):
    b=tape.from_card(blob)
    if len(b)<16: raise ValueError('missing tape header')
    magic,_,_,flags=struct.unpack_from('<4I',b)
    if magic!=tape.MAGIC2 or not flags&2:
        return tape.decode4(b),None
    if len(b)!=words*4: raise ValueError('need the entire metered slot including the footer')
    h=struct.unpack('<%dH'%(words*2),b)
    count=h[-1]
    pos=len(h)-1-2*count
    if pos<=8: raise ValueError('invalid footer')
    i=8
    runs=0
    while i<pos and h[i]:
        w=h[i]
        i+=1 if w&0x8000 else (5 if w&0x4000 else 2)
        if runs%max(1,flags>>16)==0:i+=2
        runs+=1
    if i>=pos:raise ValueError('missing tape terminator')
    decoded=tape.decode4(b)
    if len(decoded[1])-count not in (0,1):raise ValueError('clock count disagrees with pad stream')
    out=[]
    for j in range(count):
        high=h[-2-2*j]
        if high>>4!=0xc38:raise ValueError('bad timing tag at '+str(j))
        out.append((high&15)*65536+h[-3-2*j])
    return decoded,out
if __name__=='__main__':
    (info,pads),clocks=read(Path(sys.argv[1]).read_bytes())
    if clocks is None:sys.exit('Legacy tape. No clock records.')
    w=csv.writer(sys.stdout)
    w.writerow(['pad_index','clocks','saturated','over_864000'])
    for j,c in enumerate(clocks):w.writerow([j,c,int(c==1048575),int(c>864000)])
    print(f'{len(pads)} pads, {len(clocks)} completed timings',file=sys.stderr)
