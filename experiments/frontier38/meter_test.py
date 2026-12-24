import subprocess,sys,struct
from meter import tape,read
def run(exe,commands,n):
    out=subprocess.check_output([exe],input=('R\n'+commands+f'F\nD {n}\n').encode())
    return b''.join(struct.pack('<I',int(l,16)) for l in out.splitlines())
old,new=sys.argv[1:]
p=[(0,0,0,0),(1,0,0,0),(1,0,0,0),(1,2,3,4),(2,0,0,0)]*4
timings=[180,864000,864001,1048575,1050200]+list(range(200,215))
cmd=''.join(f'S {i:x}\nX {b:x} {c:x} {d:x}\nP {a:x} {n}\n' for i,((a,b,c,d),n) in enumerate(zip(p,timings)))
ref=tape.encode(p,seals=range(len(p)))
legacy=run(old,cmd,32768)
assert legacy[:len(ref)]==ref and read(legacy)[1] is None
data=run(new,cmd,32768)
for raw in (data,data[4:]+data[:4]):
    (info,pads),clocks=read(raw)
    assert (info,pads)==tape.decode4(ref)
    assert clocks==[min(n,1048575) for n in timings],clocks
print('PASS ZTP2 reference, 4 pads, repeated runs, seals, grant stalls, rotation, thresholds, saturation')
b=bytearray(data);b[-3]^=128
try:read(b)
except ValueError:pass
else:raise AssertionError('bad tag accepted')
assert read(run(new,'P 1 200\nP 2 200\n',32768))[1]==[200,200]
print('PASS damaged tag rejected and freeze respected')
full=run(new,'P 0 90\n'*32800,32768)
(_,pads),t=read(full)
assert 32700<len(t)<32768 and len(t)==len(pads) and set(t)=={90}
print('PASS capacity stop with',len(t),'committed clock records')
