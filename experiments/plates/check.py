"""the plate cart against the bake cart: he is stood under each camera of the plate wall in both; when the camera
locks, the two glasses are compared (the bake cart draws the room live; the plate cart puts the plate up and lists
no room), and one frame of each is costed on the silicon's meter with its program running.
python3 experiments/plates/check.py BAKE.zol PLATE.zol TAPE.raw.ztp CARD.bin OUTDIR"""
import sys, re, json, multiprocessing; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from zeta import gpu, spec, cabinet, deploy, profile, silicon, tape as ztape
ZB, ZP, RAW, CARD, OUT = sys.argv[1:6]; ONE = 65536; F0 = int(sys.argv[6])
real = gpu.render; gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
_, pads = ztape.decode4(ztape.from_card(open(RAW, "rb").read()))
silicon.build()
def run(z):
    names = {m.group(1): int(m.group(2)) for m in re.finditer(r"^; (\w+): \d+ words at (\d+)", open(z).read(), re.M)}
    cart = cabinet.load_cart(z); cart["sd"] = deploy.card_images(CARD)
    m = cabinet.VirtualMachine(cart); d = m.vm.dmem
    for f, p in enumerate(pads[:F0 + 1]): m.frame(*p)
    snap = m.snapshot(); out = []
    for x in (-16, -8, 0, 8, 16):
        m.restore(snap); d = m.vm.dmem
        for t in range(60):
            d[names["px"]] = (x * ONE) & 0xFFFFFFFF; d[names["pz"]] = int(20.6 * ONE)
            st = m.pack(); m.frame(0)
        dd = list(d); fb = real(dd, m._cram, m._tex)
        out.append((np.asarray(fb, np.uint8), d[names["plate_on"]], d[spec.BG_SRC], d[spec.OL_BASE], st, d[spec.CO_BASE]))
    return cart, out
cb, B = run(ZB); cp, P = run(ZP); jobs = []
for k in range(5):
    diff = int((B[k][0] != P[k][0]).any(axis=2).sum())
    print(f"camera {k}: locked {B[k][1]}/{P[k][1]}; plate cart's BG_SRC {P[k][2]}; objects listed {B[k][3]} live, {P[k][3]} under the plate; cards over the glass {B[k][5]}; pixels of the SCENE that differ {diff}")
    jobs += [(k, "live", cb, B[k][4]), (k, "plate", cp, P[k][4])]
big = lambda x: np.asarray(Image.fromarray(x).resize((640, 576), Image.NEAREST))
Image.fromarray(np.concatenate([big(B[2][0]), np.zeros((576, 8, 3), np.uint8), big(P[2][0])], 1)).save(OUT + "/platewall.png")
def cost(j): return j[0], j[1], profile.cost(dict(j[2]), [0, 0], j[3], 0)[1]["clk"]
with multiprocessing.get_context("fork").Pool(4) as pool: res = pool.map(cost, jobs)
for k in range(5):
    r = {nm: c for kk, nm, c in res if kk == k}
    print(f"camera {k}: the whole frame live {100 * r['live'] / 864000:.1f}%, under the plate {100 * r['plate'] / 864000:.1f}%")
