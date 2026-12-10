import numpy as np
from zeta import cabinet, gpu, measure, spec
T = "build/tapes/20261210-112907"; tape = "build/tapes/20261210-114334.ztp"
words = lambda p: np.fromfile(p, "<u4").tolist()
import sys
cart = cabinet.load_cart(sys.argv[1] if len(sys.argv) > 1 else "build/dev/roomlight2.zol"); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
m = cabinet.VirtualMachine(cart); pads = measure.pads_of(tape); gpu.SENSE_ONLY = True
def pic(d):
    return np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8)
out = {}
want = (240, 3000, 5200, 6660)
for f in range(max(want) + 1):
    if f in want: gpu.SENSE_ONLY = False
    m.frame(*pads[f])
    if f in want:
        d = m.vm.dmem
        out[f"hud{f}"] = pic(d)
        d2 = list(d)
        for a in range(spec.PLATE_BASE, spec.PLATE_BASE + spec.PLATE_MAX * spec.PLATE_WORDS): d2[a] = 0
        out[f"noplate{f}"] = pic(d2)
        d2[spec.DL_BASE] = 0
        out[f"bare{f}"] = pic(d2)
        gpu.SENSE_ONLY = True; print(f, flush=True)
np.savez_compressed(sys.argv[2] if len(sys.argv) > 2 else "/home/dingosquid42/Workspace/limit/swarm/style/frames.npz", **out)
