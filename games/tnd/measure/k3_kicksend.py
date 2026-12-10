"""K3 (games/tnd/docs/TND-INCARNATION.md): the flip's kick sends where it kicks (TND_KICKSEND) -- paired fixtures.

    python3 games/tnd/measure/k3_kicksend.py BASE.zol CANDIDATE.zol

test_y_in_the_boxers_flip_is_the_sweep's own setting: three bodies a unit from him (at 0, 2.1 and 4.2 radians on the
floor) as his flip's kick begins; the boxer's flip each of the four ways (L, A with the pad, Y in the flip). For each
body: what the kick took, the speed it was sent at (units a frame, its most), how straight OUT FROM HIM (1 is straight
out) and how much ALONG HIS FLIP'S WAY (1 is that way exactly) it went, and the most it was lifted. And X in the flip
(the kick, not the sweep), which should be IDENTICAL."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

L, A, X, Yb = spec.PAD_L, spec.PAD_A, spec.PAD_X, spec.PAD_Y
WAYS = {"forward": spec.PAD_UP, "back": spec.PAD_DOWN, "left": spec.PAD_LEFT, "right": spec.PAD_RIGHT}


def kick(cart, way, btn, dist=1.0):
    g = T._palace_bot(cart)
    for _ in range(3):
        T._clear_floor(g)
    ks = [k for k in range(7) if g.cell(f"e{k}_st") == 1][:3]
    for k in range(7):
        if k not in ks:
            g.d[g.syms[f"e{k}_st"]] = 0
    began, flip, best, lift, took, at, trace = None, None, {}, {k: 0 for k in ks}, {}, None, []
    for i, q in enumerate([L] * 8 + [L | A | way] * 3 + [L | way] * 5 + [L | way | btn] * 3 + [L] * 40):
        g.d[g.syms["p_hp"]] = 140
        if began is None and g.cell("yard_flip_kick"):
            began = (g.cell("px"), g.cell("pz"), {k: (g.cell(f"e{k}_pos"), g.cell(f"e{k}_pos", 1)) for k in ks})
            fx, fz = g.cell("f_evx"), g.cell("f_evz")
            fx, fz = (fx - (1 << 32) if fx >= 1 << 31 else fx), (fz - (1 << 32) if fz >= 1 << 31 else fz)
            flip = np.array([fx, fz], float)
        if began is None:
            px, pz = g.cell("px"), g.cell("pz")
            for k, a in zip(ks, (0, 2.1, 4.2)):
                x, z = px + int(dist * np.cos(a) * 65536), pz + int(dist * np.sin(a) * 65536)
                for o, w in ((0, x), (1, z), (2, x), (3, z)):
                    g.d[g.syms[f"e{k}_pos"] + o] = w & 0xFFFFFFFF
                g.d[g.syms[f"e{k}_hp"]], g.d[g.syms["lab_evx"] + k], g.d[g.syms["lab_evz"] + k] = 20, 0, 0
        g.step(q)
        if began and at is None:
            at = i
        if at is not None and i == at + 5:
            took = {k: 20 - g.cell(f"e{k}_hp") for k in ks}
        trace.append([g.cell(f"e{k}_pos") for k in ks] + [g.cell(f"e{k}_pos", 1) for k in ks])
        if began:
            for k in ks:
                v = np.array([g.cell("lab_evx", k), g.cell("lab_evz", k)], float)
                v = np.where(v >= 1 << 31, v - (1 << 32), v) / 65536
                if np.hypot(*v) > np.hypot(*best.get(k, (0, 0))):
                    best[k] = v
                ey = g.cell("lab_ey", k)
                lift[k] = max(lift[k], (ey - (1 << 32) if ey >= 1 << 31 else ey) / 65536)
    out = []
    if began is None:
        return None, trace
    px, pz, pos = began
    for k in ks:
        v = best.get(k, np.zeros(2))
        sp = float(np.hypot(*v))
        r = np.array([pos[k][0] - px, pos[k][1] - pz], float)
        r = np.where(r >= 1 << 31, r - (1 << 32), r)
        cos_out = float(v @ r / (np.hypot(*r) * sp)) if sp else 0.0
        cos_way = float(v @ flip / (np.hypot(*flip) * sp)) if sp and np.hypot(*flip) else 0.0
        out.append((took.get(k, 0), sp, cos_out, cos_way, lift[k]))
    return out, trace


def main():
    gpu.SENSE_ONLY = True
    base, cand = sys.argv[1:3]
    for name, way in WAYS.items():
        print(f"the {name} flip, Y (the sweep)")
        for tag, cart in (("  as it is", base), ("  sends   ", cand)):
            out, _ = kick(cart, way, Yb)
            print(f"{tag}: " + (" | ".join(f"took {t} speed {s:4.2f} out {o:+5.2f} his way {w:+5.2f} lift {l:4.2f}" for t, s, o, w, l in out) if out else "no kick"))
    for name, way in WAYS.items():
        a, ta = kick(base, way, X)
        b, tb = kick(cand, way, X)
        print(f"the {name} flip, X (the kick): {'IDENTICAL' if ta == tb else 'DIFFERS'}")


if __name__ == "__main__":
    main()
