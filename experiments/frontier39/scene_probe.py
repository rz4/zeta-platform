"""Run a local .zol witness against an aligned .bin tape, or a simple pad list."""
import argparse, sys, os
from pathlib import Path
# Invoked by check.sh with PYTHONPATH set to the simulation tree.
from compare import run,asm
from meter import read
import csv,hashlib
from collections import Counter
a=argparse.ArgumentParser()
a.add_argument('old');a.add_argument('new');a.add_argument('cart',type=Path)
a.add_argument('--tape',type=Path)
a.add_argument('--pads',default='0,0,0,1,1,0')
args=a.parse_args()
cart=asm.assemble(args.cart.resolve())
if args.tape:
    (_,stream),_=read(args.tape.read_bytes())
    if any(any(v[1:]) for v in stream):sys.exit('This witness driver only replays player one')
    pads=[v[0] for v in stream]
else:pads=[int(v,0) for v in args.pads.split(',')]
if not 1<=len(pads)<=100:sys.exit('Use 1 to 100 frames from reset. Use the repository replay system for long games.')
if cart.get('sd'):sys.exit('SD-dependent carts require the full repository replay environment')
x,y=[run(exe,cart,pads,None) for exe in (args.old,args.new)]
assert x[:2]==y[:2]
w=csv.writer(sys.stdout)
w.writerow(['frame','base','candidate','triangles','same_band_payloads','vertex_writes','same_band_slot_values','lease_ops','same_rgb','rgb_sha256'])
pt=pv=Counter();prev=None
for j,(t,v,c) in enumerate(y[3]):
    assert x[3][j][:2]==(t,v) and x[3][j][2][2:]==c[2:]
    t,v=Counter(t),Counter(v)
    k=320*288*3;off=j*(k+1600);rgb=y[0][off:off+k]
    w.writerow([j,x[2][j],y[2][j],sum(t.values()),sum((pt&t).values()),sum(v.values()),sum((pv&v).values()),c[-1],int(rgb==prev) if j else '',hashlib.sha256(rgb).hexdigest()])
    pt,pv,prev=t,v,rgb
