"""frames of his session WITH THEIR PROGRAM RUNNING on a silicon built from another tree (a scratch copy with a
constant or two changed): whole-frame clocks and the glass.
python3 variant.py ROOT SCRATCH TAG F..   (wants SCRATCH/vc/state_F.bin from vcache.py states)"""
import sys, json, hashlib, multiprocessing
sys.path.insert(0, sys.argv[1])
import numpy as np
from zeta import spec, profile, cabinet, silicon, deploy, tape as ztape
S, TAG = sys.argv[2], sys.argv[3]; FR = [int(x) for x in sys.argv[4:]]
Z, TP = "build/tapes/20261126-024254.palace.zol", "build/tapes/20261126-024254.ztp"
_, pads = ztape.decode(open(TP, "rb").read())
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images("build/tapes/20261121-172911.card.bin")
silicon.build()
def run(f):
    b = bytearray(open(f"{S}/vc/state_{f}.bin", "rb").read())
    off = 9 * 4; b[off:off + 4] = int(cart["imem"][0]).to_bytes(4, "little")        # the program's first word back
    st = bytes(b); p = [pads[f], pads[f + 1], pads[f + 2]]
    rows = profile.cost(dict(cart), p, st, f)
    s = silicon.SiliconMachine(dict(cart), state=st)
    for q in p: s.frame(q)
    h = hashlib.sha1(np.asarray(s.framebuffer()).tobytes()).hexdigest()[:12]; s.close()
    return f, [r["clk"] for r in rows], h
with multiprocessing.get_context("fork").Pool(4) as pool: res = pool.map(run, FR)
json.dump(res, open(f"{S}/vc/variant_{TAG}.json", "w"))
for f, c, h in res: print(TAG, f, "clocks of the three frames:", ", ".join(f"{x:,} ({100 * x / 864000:.1f}%)" for x in c), " glass", h)
