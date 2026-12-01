"""THE PLATES OF ONE WALL, drawn by the law from the game's own cameras.
The bake cart (TND_CCTV=1 TND_PLATE=bake) is the palace with the plate wall's fixed cameras and the room still
listed. It is run into play on a tape's opening, he is stood under each of the five cameras in turn, and when the
camera locks the ROOM ALONE (every listed object that is not a body, a blot or a mote) is drawn from it and kept:
92,160 words a plate, depth and colour.  -> an .npz the "use" cart carries.
python3 experiments/plates/bake.py BAKE.zol TAPE.raw.ztp CARD.bin OUT.npz"""
import sys, re, types; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
Z, RAW, CARD, OUT = sys.argv[1:5]
ONE = 65536
names = {m.group(1): int(m.group(2)) for m in re.finditer(r"^; (\w+): \d+ words at (\d+)", open(Z).read(), re.M)}
src = open(gpu.__file__).read(); old = "    own = idbuf & spec.OWNER_MASK\n"; assert src.count(old) == 1
g2 = types.ModuleType("zeta.gpu_peek"); g2.__package__ = "zeta"; g2.__file__ = gpu.__file__
exec(compile(src.replace(old, "    globals()['ZPEEK'] = zbuf.copy()\n" + old), "gpu_peek", "exec"), g2.__dict__)
real = gpu.render; gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
_, pads = ztape.decode4(ztape.from_card(open(RAW, "rb").read()))
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images(CARD)
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
f0 = None; run_ = 0; lit_ = False
for f, p in enumerate(pads[:9000]):
    m.frame(*p)
    lit_ = lit_ or d[names["palace_light"]] > 0            # (a floor's white light has come: the run has begun)
    run_ = run_ + 1 if (lit_ and d[names["palace_light"]] == 0 and d[spec.BG_SRC] == 0 and not d[names["f_dead"]]) else 0
    if run_ >= 30: f0 = f; break                 # (...and gone, thirty frames: he is playing)
assert f0 is not None, "never in play"
open(OUT + ".f0", "w").write(str(f0))
print("in play at frame", f0)
snap = m.snapshot(); OLB, ST = spec.OL_BASE, spec.OL_STRIDE; plates = []; cams = []
for k, x in enumerate((-16, -8, 0, 8, 16)):
    m.restore(snap); d = m.vm.dmem
    for t in range(200):
        d[names["px"]] = (x * ONE) & 0xFFFFFFFF; d[names["pz"]] = int(20.6 * ONE)      # (the hall's +u wall is at 22)
        m.frame(0)
        if d[names["plate_on"]]: break
    assert d[names["plate_on"]], f"camera {k} never locked"
    cam = [d[c] for c in (spec.CAM_X, spec.CAM_Y, spec.CAM_Z, spec.CAM_YAW, spec.CAM_PITCH)]
    objs = [list(d[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST]) for i in range(min(d[OLB], spec.OL_MAX))]
    room = [o for o in objs if not o[5] & (spec.OBJ_CART | spec.OBJ_BLEND)]
    dd = list(d); dd[OLB] = len(room); dd[spec.DL_BASE] = 0; dd[spec.BG_SRC] = 0
    for i, o in enumerate(room): dd[OLB + 1 + i * ST: OLB + 1 + (i + 1) * ST] = o
    fb = g2.render(dd, m._cram, m._tex); z = g2.ZPEEK; c5 = fb.astype(np.int64) >> 3
    plates.append(((z << 16) | (c5[..., 0] << 10) | (c5[..., 1] << 5) | c5[..., 2]).reshape(-1)); cams.append(cam)
    print(f"camera {k} at x {x}: locked after {t + 1} frames; lens {[c if c < 2**31 else c - 2**32 for c in cam]}; the room {len(room)} objects of {len(objs)}")
np.savez_compressed(OUT, plates=np.array(plates, np.int64), cams=np.array(cams, np.int64))
print("wrote", OUT)
