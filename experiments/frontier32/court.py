"""Generate an original tiled arcade and a spinning cartridge sentinel."""
from pathlib import Path
import math,random
from PIL import Image
import pack32
root=Path(__file__).resolve().parent
r=random.Random(77)
im=Image.new('RGB',(32,32))
for y in range(32):
    for x in range(32):
        k=min(x,y,31-x,31-y)
        a=abs(x-15.5)+abs(y-15.5)
        c=(43,46,68) if k==0 else (250,188,105) if k==2 or a in (8,9) else (135,146,174) if k==1 or a<8 else (90,99,133)
        d=r.randrange(-10,11)
        im.putpixel((x,y),tuple(min(255,b+d) for b in c))
im.save(root/'tile.png')
(root/'Court.mtl').write_text('newmtl tile\nKd 1 1 1\nmap_Kd tile.png\nnewmtl stone\nKd .24 .29 .45\nnewmtl shade\nKd .12 .14 .26\nnewmtl brass\nKd 1 .62 .23\nnewmtl glow\nKd .28 .96 .95\n')
L=['mtllib Court.mtl','vt 0 0','vt 1 0','vt 1 1','vt 0 1']
def quad(m,*ps):
    L.append('usemtl '+m)
    L.extend('v %f %f %f'%p for p in ps)
    L.extend(['f -4/1 -3/2 -2/3','f -4/1 -2/3 -1/4'])
def box(m,x,y,z,w,h,d):
    a=x-w;b=x+w;c=y-h;e=y+h;f=z-d;g=z+d
    quad(m,(a,c,f),(b,c,f),(b,e,f),(a,e,f))
    for i in (a,b):quad('shade' if m=='stone' else m,(i,c,f),(i,c,g),(i,e,g),(i,e,f))
    for j in (c,e):quad(m,(a,j,f),(b,j,f),(b,j,g),(a,j,g))
for i in range(-4,4):
    for j in range(-4,4):quad('tile',(i,-1.8,j),(i+1,-1.8,j),(i+1,-1.8,j+1),(i,-1.8,j+1))
for j in range(-4,4):
    for y in range(-2,3):quad('tile',(j,y,4),(j+1,y,4),(j+1,y+1,4),(j,y+1,4))
for z in (-3,-1,1,3):
    for x in (-2.6,2.6):
        box('stone',x,.2,z,.21,2,.21)
        for y in (-1.5,1.8):box('brass',x,y,z,.33,.09,.33)
        box('glow',x,.15,z-.225,.04,1.25,.02)
    box('stone',0,2.15,z,2.9,.22,.25)
    box('brass',0,2,z-.26,2.9,.025,.02)
for i in range(32):
    def point(j,a):return (a*math.cos(j*math.pi/16),.35+a*math.sin(j*math.pi/16),3.5)
    quad('glow' if i%4 else 'brass',point(i,1.42),point(i,1.6),point(i+1,1.6),point(i+1,1.42))
src=root/'Court.obj';src.write_text('\n'.join(L)+'\n')
pack32.build(src,root/'Court',add_actor=True,depth=163840)
