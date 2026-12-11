"""the Crucible's page with its window: opened by the pad, its lines changed, begun, and backed out of"""
import sys, numpy as np
from PIL import Image
from zeta import cabinet, gpu, spec, measure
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
def say(tag):
    print(f"{tag}: page {d[S['setup_open']]} line {d[S['setup_row']]} values {list(d[S['setup_values']:S['setup_values'] + 8])} who {bin(d[S['crucible_mask']]) if 'crucible_mask' in S else '?'}"
          f" fog {d[spec.FOG_SHIFT]} him {round((d[S['px']] - (1 << 32) if d[S['px']] >> 31 else d[S['px']]) / 65536, 1)},{round((d[S['pz']] - (1 << 32) if d[S['pz']] >> 31 else d[S['pz']]) / 65536, 1)} yaw {d[S['yaw']]} floor {d[S['palace_floor']]} cru {d[S['yard_crucible']] if 'yard_crucible' in S else '?'}"
          f" up {[d[S[f'e{k}_st']] for k in range(7)]} his hp {d[S['p_hp']]} film {d[S['film_state']]}")
U, D, LF, RT, A, B = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_LEFT, spec.PAD_RIGHT, spec.PAD_A, spec.PAD_B
n = 0
while d[S["hud_runs"]] and n < 900: step(); n += 1
print("boot: plates laid in", n, "frames; least fuel", min(fuel))
for _ in range(1400 - n): step()
tap(D); tap(A, 120); say("opened"); tap(B, 150); say("B: the title"); tap(A, 120); say("opened again"); ims = [pic()]
tap(D); tap(RT); tap(RT, 30); say("pawns up twice"); ims.append(pic())
tap(D); tap(RT); tap(D); tap(RT); tap(D); tap(RT, 30); say("common, elite, Tyrant on"); ims.append(pic())
for _ in range(200): step()
say("...200 frames on (they fight)"); ims.append(pic())
tap(D); tap(RT, 120); say("THEY: stand"); ims.append(pic())
tap(U); tap(LF); tap(U); tap(LF, 40); say("Tyrant and elite off"); ims.append(pic())
tap(A, 200); say("A: begun"); ims.append(pic())
print("least fuel left in all", min(fuel), "trap", getattr(m.vm, "trap", None))
while len(ims) % 4: ims.append(np.zeros_like(ims[0]))
sheet = np.concatenate([np.concatenate(ims[i:i + 4], 1) for i in range(0, len(ims), 4)], 0)
Image.fromarray(sheet).resize((sheet.shape[1] * 3 // 2, sheet.shape[0] * 3 // 2), Image.NEAREST).save(sys.argv[2])
