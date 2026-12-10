"""K1b (games/tnd/docs/TND-INCARNATION.md): the walk carried into the run -- paired fixtures.

    python3 games/tnd/measure/k1b_runcarry.py BASE.zol CANDIDATE.zol

Each fixture is the same pads on both carts, nobody in the way: the ground he covers a frame (units a second) from
the run's first frame, the lowest of its first twelve, how far he has gone a second on, and where he ends."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, D, L, RT = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_L, spec.PAD_RIGHT
CLICK = lambda held, then: [held | L] * 8 + [held] * 6 + [then | L] * 60      # L, let go, L held: the run (a thumb's lengths)
FIX = {
    "walk -> run, driven":        [U] * 40 + CLICK(U, U),
    "stand -> run, driven":       [0] * 40 + CLICK(0, U),
    "walk back -> run, driven":   [D] * 40 + CLICK(D, U),
    "walk -> run, pad let go":    [U] * 40 + CLICK(U, 0),
    "walk turning -> run":        [U | RT] * 40 + CLICK(U | RT, U),
    "into the wall, then run":    [U] * 420 + CLICK(U, U),
    "run -> tank -> run again":   [0] * 10 + CLICK(0, U) + [U] * 20 + CLICK(U, U),
}


def play(cart, pads):
    g = T._palace_bot(cart)
    for k in range(7):
        if g.cell(f"e{k}_st"):
            g.d[g.syms[f"e{k}_st"]] = 0
    v, run, pos = [], [], []
    for q in pads:
        x0, z0 = g.cell("px"), g.cell("pz")
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        v.append(float(np.hypot(g.cell("px") - x0, g.cell("pz") - z0)) / 65536 * 60)
        run.append(g.cell("f_frun"))
        pos.append((g.cell("px") / 65536, g.cell("pz") / 65536))
    return np.array(v), np.array(run), np.array(pos)


def main():
    gpu.SENSE_ONLY = True
    base, cand = sys.argv[1:3]
    for name, pads in FIX.items():
        print(name)
        for tag, cart in (("  as it is", base), ("  carried ", cand)):
            v, run, pos = play(cart, pads)
            on = np.flatnonzero((run[1:] == 1) & (run[:-1] == 0)) + 1
            i = int(on[-1])
            gone = float(np.hypot(*(pos[min(i + 59, len(pos) - 1)] - pos[i - 1])))
            print(f"{tag}: before {v[i-3:i].mean():5.2f} | run's first 8: {' '.join(f'{x:4.1f}' for x in v[i:i+8])} | lowest of 12 {v[i:i+12].min():5.2f}"
                  f" | biggest jump a frame {np.abs(np.diff(v[i-1:i+12])).max():4.1f} | a second on {gone:5.2f} units | ends ({pos[-1][0]:.2f}, {pos[-1][1]:.2f})")


if __name__ == "__main__":
    main()
