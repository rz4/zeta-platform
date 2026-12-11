"""the tutorial's menus by the pad: bounds, open, back, out; the page's picture; the title and a Forge run after"""
import sys, numpy as np
from PIL import Image
sys.path.insert(0, 'games/tnd')
from zeta import cabinet, gpu, spec, measure
import tutorial as TU
T = "build/tapes/20261210-165628"
words = lambda p: np.fromfile(p, "<u4").tolist()
cart = cabinet.load_cart(sys.argv[1]); cart.setdefault("sd", {})
for slot, f in ((7, T + ".tnd-music.bin"), (6, T + ".film.bin"), (4, T + ".card4.bin")):
    cart["sd"][slot] = words(f)
S = {n: a for n, (a, w) in measure.names(sys.argv[1]).items()}
m = cabinet.VirtualMachine(cart); gpu.SENSE_ONLY = True; d = m.vm.dmem
fuel = []
def step(b=0):
    m.frame(b, 0, 0, 0); fuel.append(m.vm.fuel_left)
def pic():
    gpu.SENSE_ONLY = False; step()
    im = np.array(gpu.compose(np.array(gpu.render(d, m._cram, m._tex if m._tex_bands is None else m._tex_bands, far=m._far_words)), d)).astype(np.uint8)
    gpu.SENSE_ONLY = True; return im
def tap(b, wait=12):
    for _ in range(4): step(b)
    for _ in range(wait): step()
U, D, A, B = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_A, spec.PAD_B
n = 0
while d[S["hud_runs"]] and n < 900: step(); n += 1
print("boot: plates laid in", n, "frames; least fuel left", min(fuel))
marks0 = list(d[S["yard_marks"]:S["yard_marks"] + 14])
for _ in range(1300 - n): step()
tap(D); tap(D); tap(A, 150)
row = lambda: hex(d[S["setup_row"]])
print("opened", d[S["setup_open"]], row())
ims = [pic()]
tap(U); print("up at the top", row())
for _ in range(10): tap(D)
print("down x10 (the last group)", row()); ims.append(pic())
tap(A, 40); print("A: open", row()); ims.append(pic())
for _ in range(10): tap(D)
print("down x10 (the last move)", row()); ims.append(pic())
tap(A); print("A inside: nothing", row())
tap(B, 30); print("B: its list shut", row())
for _ in range(10): tap(U)
print("up x10", row()); tap(A, 60); tap(D, 60); ims.append(pic()); print("first group, second move", row())
tap(B); tap(B, 80); print("B B: out", d[S["setup_open"]], "film", d[S["film_state"]]); ims.append(pic())
print("marks as at boot:", marks0 == list(d[S["yard_marks"]:S["yard_marks"] + 14]), "view word", hex(d[spec.CAM_ORTHO]))
for _ in range(60): step()
tap(U); tap(U); tap(A); tap(A, 240)      # the Forge, ENTER
print("the Forge: setup_open", d[S["setup_open"]], "film", d[S["film_state"]], "stand", d[S["crucible_stand"]] if "crucible_stand" in S else "?", "crucible", d[S["yard_crucible"]] if "yard_crucible" in S else "?",
      "marks as at boot:", marks0 == list(d[S["yard_marks"]:S["yard_marks"] + 14]), "bodies up", [d[S[f"e{k}_st"]] for k in range(7)])
ims.append(pic())
print("trap", getattr(m.vm, "trap", None), "least fuel left in all", min(fuel))
while len(ims) % 4: ims.append(np.zeros_like(ims[0]))
sheet = np.concatenate([np.concatenate(ims[i:i + 4], 1) for i in range(0, len(ims), 4)], 0)
Image.fromarray(sheet).resize((sheet.shape[1] * 3 // 2, sheet.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
