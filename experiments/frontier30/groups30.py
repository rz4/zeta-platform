"""Check table coverage for 248 discrete scripted camera states plus fallback."""
from track30 import encode_groups,bands,descriptor
v=[(-28000,-30000,0),(28000,-30000,0),(0,-10000,1000)]
poses=[(0,0,0,0,0,262144,i*100,0,(i-124)*128,(i-124)&1023,
        (i//6-20)&1023,(i//10-12)&1023) for i in range(249)]
groups=[poses[i:i+8] for i in range(0,248,8)]
ram,select=encode_groups(0,[(v,[(0,1,2,0xffffff)])],groups)
assert select(poses[-1])==descriptor(0,1,0)
for j,p in enumerate(poses[:-1]):
    index=j//8+1
    assert select(p)==descriptor(0,1,index)
    mask=ram[1024-index]>>18
    assert (mask & bands(v,p))==bands(v,p)
assert ram[0]>>18==511
print('PASS 248 grouped poses and unknown-pose fallback (software only)')
