"""Independent schedule check for the short-list branch in frontier40.patch."""
from itertools import product
def walk(skip,long_list,gaze,perception):
    v=0
    writes=[]
    prev=None
    beats=0
    while v<520:
        if v>=512:
            if gaze:writes.append(('gaze',v-512))
        elif v and (v<=64 or long_list):
            writes.append(('vis',v-1,prev))
        prev=v%512
        v=512 if skip and not long_list and v==64 else v+1
        beats+=1
    if perception:
        for i in range(511):
            writes.extend([('box',i),('count',i)])
    return writes,beats
if __name__=='__main__':
    for ptr in range(65536):
        long_list=0<ptr<=13317
        assert long_list==((ptr>>14)==0 and 0<(ptr&16383)<=13317)
    for long_list,gaze,perception in product([False,True],repeat=3):
        a,b=[walk(skip,long_list,gaze,perception) for skip in (False,True)]
        assert a[0]==b[0] and a[1]-b[1]==(0 if long_list else 447)
        assert all(x[1]==x[2] for x in b[0] if x[0]=='vis')
    print('PASS schedule model, eight list/gaze/perception combinations and 65536 pointer values')
