"""where a wall's cameras can stand. The plaza is not an empty box: a stand by rule (ten units from the wall,
every eight along it) put three of five cameras inside a house. For each of the five stretches of the wall he is
stood in it, the bake cart's stand table is written in place with each candidate in turn, the game lists the room
for that lens, and the candidate is scored by how many pixels of HIM the glass shows.
python3 experiments/plates/stands.py BAKE.zol TAPE.raw.ztp CARD.bin F0  -> the table, as TND_STANDS wants it"""
import sys, re; sys.path.insert(0, ".")
import numpy as np
from zeta import gpu, spec, cabinet, deploy, tape as ztape
Z, RAW, CARD, F0 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); ONE = 65536
names = {m.group(1): int(m.group(2)) for m in re.finditer(r"^; (\w+): \d+ words at (\d+)", open(Z).read(), re.M)}
real = gpu.render; gpu.render = lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8)
_, pads = ztape.decode4(ztape.from_card(open(RAW, "rb").read()))
cart = cabinet.load_cart(Z); cart["sd"] = deploy.card_images(CARD)
m = cabinet.VirtualMachine(cart); d = m.vm.dmem
for f, p in enumerate(pads[:F0 + 1]): m.frame(*p)
snap = m.snapshot(); T = names["plate_stands"]; best = []
for k, x in enumerate((-16, -8, 0, 8, 16)):
    sc = []
    for back in (4.0, 5.5, 7.0, 8.5, 10.0, 12.0):
        for off in (-3.0, -1.5, 0.0, 1.5, 3.0):
            tot = 0; ok = True
            for hx, hz in ((x - 3, 20.6), (x + 3, 20.6), (x, 19.4), (x, 21.2)):      # four places he may stand in the stretch
                m.restore(snap); d = m.vm.dmem
                d[T + 2 * k] = int((x + off) * ONE) & 0xFFFFFFFF; d[T + 2 * k + 1] = int((22.0 - back) * ONE)
                for t in range(24):
                    d[names["px"]] = int(hx * ONE) & 0xFFFFFFFF; d[names["pz"]] = int(hz * ONE); m.frame(0)
                if not d[names["plate_on"]]: ok = False; break
                dd = list(d); real(dd, m._cram, m._tex)
                n = min(dd[spec.OL_BASE], spec.OL_MAX)
                him = sum(dd[spec.VIS_BASE + i] for i in range(n) if dd[spec.OL_BASE + 1 + i * 6 + 5] & spec.OBJ_CART and abs(((dd[spec.OL_BASE + 1 + i * 6 + 1] + 2**31) % 2**32 - 2**31) - int(hx * ONE)) < ONE // 2)
                if him < 60: ok = False; break
                tot += min(him, 900)
            if ok: sc.append((tot, x + off, 22.0 - back))
    sc.sort(reverse=True); best.append(sc[0] if sc else None)
    print(f"stretch {k} (x {x}): {len(sc)} of 30 stands show him from all four places; best {sc[:3]}", flush=True)
print("TND_STANDS=" + ";".join(f"{b[1]},{b[2]}" for b in best) if all(best) else "NO STAND for a stretch")
