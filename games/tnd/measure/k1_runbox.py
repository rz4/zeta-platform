"""K1 (games/tnd/docs/TND-INCARNATION.md): the run's own pace carried into the boxer (TND_RUNBOX) -- paired fixtures.

    python3 games/tnd/measure/k1_runbox.py BASE.zol CANDIDATE.zol

The same pads on both carts, nobody in the way. From the run into the boxer there is always a tank frame between
(L let go, L pressed again); the boxer's carry read that tank frame's ground. Each fixture: the ground he covers a
frame (units a second) about the boxer's first frame, how far he goes in the 30 frames from it, and -- for the ones
that should not change -- whether every frame's place, velocity and stance is IDENTICAL on the two carts."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, D, L, A, RT = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_L, spec.PAD_A, spec.PAD_RIGHT
RUN = [L] * 6 + [0] * 4 + [L | U] * 70                          # L twice, held: the run, driven (a thumb's lengths)
BOX = lambda gap, pad, after=U: RUN + [pad] * gap + [L | after] * 40     # let go `gap` frames, then L: the boxer
FIX = {                                                          # (name, pads, should it change?)
    "run -> boxer, L let go 3 frames, stepping in":    (BOX(3, U), True),
    "run -> boxer, L let go 3 frames, pad let go":     (BOX(3, 0, 0), True),
    "run -> boxer, L let go 6 frames, stepping in":    (BOX(6, U), True),
    "run -> boxer, L let go 10 frames, stepping in":   (BOX(10, U), True),
    "run turning -> boxer, 4 frames":                  (RUN[:-30] + [L | U | RT] * 30 + [U | RT] * 4 + [L | U] * 40, True),
    "run -> boxer, L let go 14 frames (past it)":      (BOX(14, U), False),
    "run -> tank, no boxer":                           (RUN + [U] * 50, False),
    "stand -> boxer":                                  ([0] * 40 + [L | U] * 40, False),
    "walk -> boxer":                                   ([U] * 40 + [L | U] * 40, False),
    "run -> tank's dodge -> boxer":                    (RUN + [U] * 2 + [U | A] * 4 + [U] * 2 + [L | U] * 40, False),
    "run, a jump, L let go aloft -> boxer":            (RUN + [L | U | A] * 4 + [U] * 3 + [L | U] * 40, False),
    "run -> boxer -> run -> boxer (twice)":            (BOX(3, U) + [0] * 4 + [L] * 6 + [0] * 4 + [L | U] * 50 + [U] * 3 + [L | U] * 30, True),
    "into the wall, run, boxer":                       ([U] * 420 + RUN + [U] * 3 + [L | U] * 40, None),
}


def play(cart, pads):
    g = T._palace_bot(cart)
    for k in range(7):
        g.d[g.syms[f"e{k}_st"]] = 0
    rows = []
    for q in pads:
        x0, z0 = g.cell("px"), g.cell("pz")
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        rows.append((float(np.hypot(g.cell("px") - x0, g.cell("pz") - z0)) / 65536 * 60, g.cell("px"), g.cell("pz"),
                     g.cell("f_vx"), g.cell("f_vz"), g.cell("f_sty"), g.cell("f_frun"), g.cell("f_spd"), g.cell("f_py")))
    return np.array(rows, dtype=np.float64)


def main():
    gpu.SENSE_ONLY = True
    base, cand = sys.argv[1:3]
    for name, (pads, changes) in FIX.items():
        a, b = play(base, pads), play(cand, pads)
        same = np.array_equal(a[:, 1:], b[:, 1:])
        diff = np.flatnonzero(np.any(a[:, 1:] != b[:, 1:], axis=1))
        box = np.flatnonzero((a[1:, 5] == 2) & (a[:-1, 5] != 2)) + 1
        print(f"{name}: {'IDENTICAL' if same else f'parts at frame {diff[0]} of {len(pads)}'}"
              + ("" if changes is None else ("  (meant to change)" if changes else "  (meant to be identical)"))
              + ("" if changes is None or same == (not changes) else "   <-- NOT AS MEANT"))
        if len(box):
            i = int(box[-1])
            for tag, r in (("  as it is", a), ("  run kept", b)):
                gone = float(np.hypot(r[min(i + 29, len(r) - 1), 1] - r[i - 1, 1], r[min(i + 29, len(r) - 1), 2] - r[i - 1, 2])) / 65536
                print(f"{tag}: the run's last {r[i-8:i-2, 0].max():5.2f} | the 3 before the boxer {' '.join(f'{x:4.1f}' for x in r[i-3:i, 0])}"
                      f" | the boxer's first 8 {' '.join(f'{x:4.1f}' for x in r[i:i+8, 0])} | 30 frames on {gone:5.2f} units"
                      f" | biggest jump a frame {np.abs(np.diff(r[i-3:i+12, 0])).max():4.1f}")


if __name__ == "__main__":
    main()
