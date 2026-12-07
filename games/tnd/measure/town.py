"""W0 (games/tnd/docs/TND-WORLD-STREAM.md): what a session lists of the TOWN, frame by frame, and how fast he covers ground.
python3 town.py FILM_CART.zol GAME.zol TAPE.ztp [MUSIC.bin]"""
import sys, re, collections; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, tape as ztape
gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
FILM, GAME, TP = sys.argv[1:4]
sym = {m.group(1): (int(m.group(3)), int(m.group(2))) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", open(GAME).read(), re.M)}
cart = cabinet.load_cart(FILM)
if len(sys.argv) > 4:
    cart["sd"][7] = [int(w) for w in np.fromfile(sys.argv[4], dtype="<u4")]
pieces = {a: n for n, (a, k) in sym.items() if n.startswith("piece_") and k > 8}
named = {a: n for n, (a, k) in sym.items() if k >= 8}
pads = ztape.read4(TP)
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
fight = 0; npc = []; nob = []; faces = []; kinds = collections.Counter(); others = collections.Counter(); spd = []; last = None
for f, p in enumerate(pads):
    m.frame(*ztape.four(p))
    if f < 300 or d[sym["film_state"][0]] or d[sym["mode"][0]] != 1:
        last = None; continue
    fight += 1
    ol, n = spec.object_list(d)
    k = fc = 0
    for o in range(n):
        mb = s32(d[ol + 1 + o * spec.OL_STRIDE]); fl = d[ol + 1 + o * spec.OL_STRIDE + 5]
        if mb in pieces:
            k += 1; fc += d[mb + 1]; kinds[pieces[mb]] += 1
        elif not fl & spec.OBJ_CART and mb in named:
            others[named[mb]] += 1
        elif fl & spec.OBJ_CART:
            others["(cart meshes)"] += 1
    npc.append(k); nob.append(n); faces.append(fc)
    x, z = s32(d[sym["px"][0]]) / 65536, s32(d[sym["pz"][0]]) / 65536
    if last: spd.append(float(np.hypot(x - last[0], z - last[1])))
    last = (x, z)
npc, nob, faces, spd = map(np.array, (npc, nob, faces, spd))
print(f"{fight:,} frames of the fight")
print(f"objects a frame: median {int(np.median(nob))}, most {nob.max()}")
print(f"TOWN pieces a frame: median {int(np.median(npc))}, most {npc.max()}; their faces: median {int(np.median(faces))}, most {faces.max()}")
print("pieces listed, by kind (frames):", dict(kinds.most_common()))
print("the rest of the list, a frame on average:", {k: round(v / fight, 1) for k, v in others.most_common(12)})
print(f"his pace, units a frame: median {np.median(spd):.3f}, 95th {np.percentile(spd, 95):.3f}, most {spd.max():.3f}  (a block is 16 units: at the 95th, a block every {16 / np.percentile(spd, 95) / 60:.1f} s)")
print("fog:", "near", d[spec.FOG_NEAR] / 512, "shift", d[spec.FOG_SHIFT])
