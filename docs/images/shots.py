"""shots.py -- the documentation's pictures, from TEAR NOT DEMON's city card on the law (the same pixels the Pocket shows).

    python3 docs/images/shots.py CART.zol MUSIC.bin TAPE_STEM

CART is a city card (games/tnd/measure/build_city_card.sh); MUSIC its build's tnd-music.bin (the HUD's runs are in it);
TAPE_STEM a recorded session whose card files (.film.bin, .card4.bin) stand in for the Pocket's card. Writes the PNGs
beside this file at twice the panel's size.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from zeta import cabinet, gpu, measure, spec

zol, mus, T = sys.argv[1:4]
OUT = Path(__file__).parent
w = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(zol)
cart["sd"] = {7: w(mus), 6: w(T + ".film.bin"), 4: w(T + ".card4.bin")}
m = cabinet.VirtualMachine(cart)
d = m.vm.dmem
S = {n: a for n, (a, _) in measure.names(zol).items()}
gpu.SENSE_ONLY = True
sg = lambda v: v - (1 << 32) if v >> 31 else v


def run(n, pad=0):
    for _ in range(n):
        m.frame(pad, 0, 0, 0)
        assert not m.vm.trapped


def shot(name):
    gpu.SENSE_ONLY = False
    m.frame(0, 0, 0, 0)
    gpu.SENSE_ONLY = True
    Image.fromarray(np.asarray(m.panel()).astype(np.uint8)).resize((640, 576), Image.NEAREST).save(OUT / name)
    print("wrote", OUT / name)


def put(x, z, yaw):
    d[S["px"]], d[S["pz"]] = int(x * 65536) & 0xFFFFFFFF, int(z * 65536) & 0xFFFFFFFF
    d[S["yaw"]] = d[S["cam_yaw"]] = yaw


# the title, once the HUD is in
n = 0
while n < 3000:
    m.frame(0, 0, 0, 0)
    n += 1
    if n > 100 and d[S["hud_runs"]] == 0:
        break
run(120)
shot("tnd-title.png")
# into the city, and a walk until the streets send their gang
run(10, spec.PAD_UP)
run(20)
run(10, spec.PAD_A)
run(400)
for k in range(24):
    run(20, spec.PAD_UP if k % 6 < 4 else spec.PAD_RIGHT)
shot("tnd-street.png")
# a sealed crossing between two sectors, and a locked one
OXA, OYA = 120, 120
CM = S["arena_block"]
side = lambda k, s: (d[CM + k] >> (2 * s)) & 3
cands = [(abs(u - 7) + abs(v - 6), u, v) for v in range(1, 13) for u in range(2, 14)
         if (d[CM + u + 16 * v] >> 8) & 1 and side(u + 16 * v + 16, 0) and side(u + 16 * v, 2)]
if cands:
    _, u, v = min(cands)
    fx, fz = OYA - 16 * v - 8, u * 16 - OXA
    for _ in range(3):
        put(fx + 15, fz, 256)
        run(2)
    shot("tnd-seal.png")
# the pause's map: in, then out to the regions
for k in range(7):                                  # (the map is shown only in a moment of peace: nobody standing in sight)
    if f"e{k}_st" in S:
        d[S[f"e{k}_st"]] = 0
run(6)
for s in range(0, 313, 3):
    m.vm.far[0xF00000 + s] = 0x5A17ED01             # (some sectors been in, as a run would leave them)
run(3, spec.PAD_START)
run(40)
run(45, spec.PAD_X)
run(30)
shot("tnd-map.png")
run(60, spec.PAD_X)
run(40)
shot("tnd-map-regions.png")
