"""Logical bank/row/slice round trip. This is arithmetic, not a Quartus fit."""
from math import ceil
total=0
for name,depth,width,reported in [('tmem',27200,15,53),('cmem',10240,15,18)]:
    n=ceil(depth/2048)
    buf=[[0]*2048 for _ in range(n*3)]
    for i in range(depth):
        bank,row=divmod(i,2048)
        x=(i*10949+3997)&32767
        for j in range(3):buf[bank*3+j][row]=(x>>(5*j))&31
    for i in reversed(range(depth)):
        bank,row=divmod(i,2048)
        x=sum(buf[bank*3+j][row]<<(5*j) for j in range(3))
        assert x==(i*10949+3997)&32767
    print(name,depth,'addresses PASS. Reported',reported,'target',len(buf),'potential saving',reported-len(buf))
    total+=reported-len(buf)
print('Target free before a second colour plane',4+total,'after 15 blocks',4+total-15)
