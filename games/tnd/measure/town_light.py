"""W1's question, to be LOOKED at (games/tnd/docs/TND-WORLD-STREAM.md): the town as it is lit now, against the town as a cart
mesh would have it -- its faces at the light's resting value whatever the frame's light is. Frames of a tape where the
light is furthest from rest (a flash, the gutter's flicker, the floor's white light) and one at rest, each painted
both ways: left as it is, right the town unlit.
python3 town_light.py FILM_CART.zol GAME.zol TAPE.ztp OUTDIR [MUSIC.bin]"""
import sys, re, collections; sys.path.insert(0, ".")
import numpy as np
from PIL import Image
from zeta import gpu, spec, cabinet, tape as ztape
real = gpu.render; blank = np.zeros((spec.H, spec.W, 3), np.uint8)
FILM, GAME, TP, OUT = sys.argv[1:5]
sym = {m.group(1): (int(m.group(3)), int(m.group(2))) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(GAME).read(), re.M)}
pieces = {a for n, (a, k) in sym.items() if n.startswith("piece_") and k > 8}
empty = sym["piece_1111"][0]
pads = ztape.read4(TP)
def machine():
    c = cabinet.load_cart(FILM)
    if len(sys.argv) > 5: c["sd"][7] = [int(w) for w in np.fromfile(sys.argv[5], dtype="<u4")]
    return cabinet.VirtualMachine(c)
gpu.render = lambda *a, **k: blank
m = machine(); d = m.vm.dmem; rows = []
for f, p in enumerate(pads):
    m.frame(*ztape.four(p))
    if f < 300 or d[sym["film_state"][0]] or d[sym["mode"][0]] != 1 or d[sym["f_dead"][0]]: continue
    rows.append((f, d[spec.LIGHT_AMB], d[spec.LIGHT_DIF], d[sym["palace_light"][0]]))
r = np.array(rows)
rest = collections.Counter(map(tuple, r[:, 1:3])).most_common(1)[0][0]
print("the light at rest (amb, dif):", rest, "; frames away from it:", int(((r[:, 1] != rest[0]) | (r[:, 2] != rest[1])).sum()), "of", len(r),
      "; frames of the floor's light:", int((r[:, 3] > 0).sum()))
want = {"at rest": int(r[(r[:, 1] == rest[0]) & (r[:, 2] == rest[1]) & (r[:, 3] == 0)][len(r) // 3 % max(1, int(((r[:, 1] == rest[0]) & (r[:, 2] == rest[1]) & (r[:, 3] == 0)).sum())), 0]),
        "brightest flash": int(r[np.argmax(r[:, 1]), 0]), "darkest flicker": int(r[np.argmin(r[:, 1] + r[:, 2]), 0])}
if (r[:, 3] > 0).any():
    want["the floor's light"] = int(r[np.argmax(r[:, 3]), 0])
print(want, {k: tuple(int(x) for x in r[r[:, 0] == v][0][1:]) for k, v in want.items()})
m = machine(); d = m.vm.dmem; at = {v: k for k, v in want.items()}; panels = []
for f, p in enumerate(pads[:max(at) + 1]):
    m.frame(*ztape.four(p))
    if f not in at: continue
    tex = m._tex if m._tex_bands is None else m._tex_bands
    def paint(dm): return gpu.grade(gpu.compose(real(dm, m._cram, tex, far=m._far_words), dm), dm)
    a = paint(d)
    d2 = list(d); ol, n = spec.object_list(d)
    for o in range(n):
        if gpu.s32(d[ol + 1 + o * spec.OL_STRIDE]) in pieces: d2[ol + 1 + o * spec.OL_STRIDE] = empty
    town = (paint(d2) != a).any(2)                       # the town's own pixels
    d3 = list(d); d3[spec.LIGHT_AMB], d3[spec.LIGHT_DIF] = rest
    b = a.copy(); b[town] = paint(d3)[town]
    print(f"{at[f]:18s} frame {f}: the town's pixels {int(town.sum())}; of them changed by being unlit {int((a != b).any(2).sum())}")
    row = np.concatenate([a, np.zeros((spec.H, 6, 3), np.uint8) + 60, b], 1)
    Image.fromarray(row).resize((row.shape[1] * 2, row.shape[0] * 2), Image.NEAREST).save(f"{OUT}/{at[f].replace(' ', '-').replace(chr(39), '')}.png")
