"""THE SURVEILLANCE PLATE, tried (the player, 2026-12-01: "we have the 3D be in open ground, but as players get close
to the wall then its smoothly switches to them fighting on a plate. Think surveillance cameras").
A frame of his session; the lens put where a camera on the wall would hang; the TOWN drawn once by the law itself
from there and kept as a plate (colour and depth); then the same frame drawn two ways -- everything live, and the
plate with only the bodies live -- compared pixel for pixel, and both costed on the silicon's meter.
python3 experiments/plates/surveil.py OUTDIR FRAME"""
import sys, json, multiprocessing; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from zeta import gpu, spec, profile, cabinet, silicon, deploy, tape as ztape
OUT, FR = sys.argv[1], int(sys.argv[2])
Z, TP = "build/layer15-retina/tnd-song.zol", "build/tapes/bisect/round7-i.full.ztp"
real = gpu.render; gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
_, pads = ztape.decode4(open(TP, "rb").read())
silicon.build()
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/core-retina/bisH/build/pocket/Assets/zeta/common/card.bin")
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
for f, p in enumerate(pads[:FR]): m.frame(*p)
m.vm.imem[0] = 0                                             # the program halts: the frame is what is listed
ONE = 65536; OLB, ST = spec.OL_BASE, spec.OL_STRIDE
s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
objs = [list(d[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST]) for i in range(min(d[OLB], spec.OL_MAX))]
town = [o for o in objs if not o[5] & (spec.OBJ_CART | spec.OBJ_BLEND)]
live = [o for o in objs if o[5] & (spec.OBJ_CART | spec.OBJ_BLEND)]
def put(o):
    d[OLB] = len(o)
    for i, x in enumerate(o): d[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST] = x
# the camera on the wall: where the game's lens is, lifted, pulled back along its own heading, tipped down
cx, cy, cz, yaw = s32(d[spec.CAM_X]), s32(d[spec.CAM_Y]), s32(d[spec.CAM_Z]), d[spec.CAM_YAW] & 1023
th = 2 * np.pi * yaw / 1024
game_cam = (d[spec.CAM_X], d[spec.CAM_Y], d[spec.CAM_Z], d[spec.CAM_YAW], d[spec.CAM_PITCH])
def panel(dd): dd = list(dd); fb = real(dd, m._cram, m._tex); return np.asarray(gpu.grade(gpu.compose(fb, dd), dd), np.uint8), fb
shot_game, _ = panel(d)
import os
BACK, UP, TIP, SGN = (float(x) for x in os.environ.get("SURVEIL", "1.5,1.6,48,1").split(","))
if os.environ.get("SURVEIL_TRY"):
    for k, (b_, u_, t_, s_) in enumerate(((1.5, 1.6, 48, 1), (1.5, 1.6, 48, -1), (1.5, 1.6, -48, 1), (1.5, 1.6, -48, -1))):
        dd = list(d); dd[spec.CAM_X] = int(cx + s_ * np.sin(th) * b_ * ONE) & 0xFFFFFFFF; dd[spec.CAM_Z] = int(cz - s_ * np.cos(th) * b_ * ONE) & 0xFFFFFFFF
        dd[spec.CAM_Y] = int(cy + u_ * ONE) & 0xFFFFFFFF; dd[spec.CAM_PITCH] = (dd[spec.CAM_PITCH] + int(t_)) & 1023
        Image.fromarray(panel(dd)[0]).save(f"{OUT}/try_{k}.png")
    raise SystemExit("tries written")
d[spec.CAM_X] = int(cx + SGN * np.sin(th) * BACK * ONE) & 0xFFFFFFFF; d[spec.CAM_Z] = int(cz - SGN * np.cos(th) * BACK * ONE) & 0xFFFFFFFF
d[spec.CAM_Y] = int(cy + UP * ONE) & 0xFFFFFFFF; d[spec.CAM_PITCH] = (d[spec.CAM_PITCH] + int(TIP)) & 1023
dl_n = d[spec.DL_BASE]
shot_live, fb_live = panel(d)
# the plate: the town alone, from the camera, by the law -- colour and depth
src = open(gpu.__file__).read(); old = "    own = idbuf & spec.OWNER_MASK\n"; assert src.count(old) == 1
import types
g2 = types.ModuleType("zeta.gpu_peek"); g2.__package__ = "zeta"; g2.__file__ = gpu.__file__
exec(compile(src.replace(old, "    globals()['ZPEEK'] = zbuf.copy()\n" + old), "gpu_peek", "exec"), g2.__dict__)
put(town); d[spec.DL_BASE] = 0
dd = list(d); fbt = g2.render(dd, m._cram, m._tex); zt = g2.ZPEEK
c5 = fbt.astype(np.int64) >> 3
words = (zt << 16) | (c5[..., 0] << 10) | (c5[..., 1] << 5) | c5[..., 2]
KT = type(next(iter(cart["cram"]))); BG0 = max(int(k) for k in cart["cram"]) + 64
c2 = dict(cart); cr = dict(cart["cram"])
for i, w in enumerate(words.reshape(-1).tolist()): cr[KT(BG0 + i)] = int(w)
c2["cram"] = cr
m2 = cabinet.VirtualMachine(c2)
d[spec.DL_BASE] = dl_n
jobs = []
put(objs); d[spec.BG_SRC] = 0; jobs.append(("everything live", m.pack(), cart))
put(live); d[spec.BG_SRC] = BG0
shot_plate, fb_plate = (lambda dd: (np.asarray(gpu.grade(gpu.compose(real(dd, m2._cram, m2._tex), dd), dd), np.uint8), None))(list(d))
jobs.append(("the plate, bodies live", m.pack(), c2))
diff = int((shot_live != shot_plate).any(axis=2).sum())
print(f"frame {FR}: {len(town)} town objects, {len(live)} live (bodies, shadows); pixels that differ between the two: {diff} of {spec.W * spec.H}")
big = lambda x: np.asarray(Image.fromarray(x).resize((spec.W * 2, spec.H * 2), Image.NEAREST))
gap = np.zeros((spec.H * 2, 8, 3), np.uint8)
Image.fromarray(np.concatenate([big(shot_game), gap, big(shot_live), gap, big(shot_plate)], 1)).save(f"{OUT}/surveil_{FR}.png")
def run(j): return j[0], profile.cost(dict(j[2]), [(0, 0, 0, 0)] * 2 if False else [0, 0], j[1], FR)[1]
with multiprocessing.get_context("fork").Pool(2) as pool: res = pool.map(run, jobs)
for nm, r in res: print(f"  {nm:26s} {r['clk']:8,} clocks = {100 * r['clk'] / 864000:.1f}% of the frame (the picture alone)  " + " ".join(f"{k} {v:,}" for k, v in r.items() if k in ("clr", "walk", "seq")))
