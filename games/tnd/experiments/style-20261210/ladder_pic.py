import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec
T = "build/tapes/20261210-142514"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True
def pic():
    gpu.SENSE_ONLY = False; m.frame(0, 0, 0, 0)
    im = np.array(gpu.render(m.vm.dmem, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)).astype(np.uint8)
    gpu.SENSE_ONLY = True; return im
def tap(b, wait=14):
    for _ in range(4): m.frame(b, 0, 0, 0)
    for _ in range(wait): m.frame(0, 0, 0, 0)
D, U, A, B = spec.PAD_DOWN, spec.PAD_UP, spec.PAD_A, spec.PAD_B
for _ in range(900): m.frame(0, 0, 0, 0)
ims = [pic()]                                  # the ladder: THE CITY (shut) chosen
tap(D); ims.append(pic())                      # THE FORGE
tap(A); ims.append(pic())                      # the Forge's menu: ENTER
tap(D); tap(A, 30); ims.append(pic())          # RECORDS: the page
tap(B); tap(D); ims.append(pic())              # back; REPLAY (shut)
tap(A); tap(D); tap(A, 20); ims.append(pic())  # RESET RECORD: asks
tap(B); tap(B); tap(D); tap(D); ims.append(pic())   # back up; TUTORIAL (shut)
tap(U); tap(U); tap(A); tap(A, 260); ims.append(pic())   # THE FORGE, ENTER: the run
row = np.concatenate([np.concatenate(ims[:4], 1), np.concatenate(ims[4:], 1)], 0)
Image.fromarray(row).resize((row.shape[1] * 3 // 2, row.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
