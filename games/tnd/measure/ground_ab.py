import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, measure
T = "build/tapes/20261210-112907"; tape = "build/tapes/20261210-114334.ztp"
words = lambda p: np.fromfile(p, "<u4").tolist()
ms = []
for z in ("build/dev/roomlight2.zol", "build/dev/roomlight3.zol"):
    cart = cabinet.load_cart(z); cart.setdefault("sd", {})
    for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
        cart["sd"][slot] = words(f)
    ms.append(cabinet.VirtualMachine(cart))
pads = measure.pads_of(tape); gpu.SENSE_ONLY = True
best = (0, None, None, None); same = True
def pic(m):
    return np.array(gpu.render(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.int32)
for f in range(7000):
    shot = f >= 1500 and f % 45 == 0
    if shot: gpu.SENSE_ONLY = False
    for m in ms: m.frame(*pads[f])
    if shot:
        a, b = pic(ms[0]), pic(ms[1]); gpu.SENSE_ONLY = True
        d = int((np.abs(a - b).sum(-1) > 0).sum())
        if d > best[0]: best = (d, f, a, b)
print("most pixels differing", best[0], "at frame", best[1])
if best[1] is not None:
    row = np.concatenate([best[2], best[3]], 1).astype(np.uint8)
    Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST).save(sys.argv[1])
