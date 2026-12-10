"""K1 (games/tnd/docs/TND-INCARNATION.md): the run's entry sets its pace, lower as well as higher (TND_RUNFRESH) --
paired fixtures.

    python3 games/tnd/measure/k1_runfresh.py BASE.zol CANDIDATE.zol

The same pads on both carts, nobody in the way. f_spd, the run's pace, is written by nothing at a change of stance:
out of a run into the boxer and back into the run, the run began again at the old pace whatever he had kept. Each
fixture: the pace and the ground he covers (units a second) over the second run's first frames, how far he goes in
the second it lasts; and whether every frame's place, velocity, stance and pace is IDENTICAL on the two carts."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, D, L, A, X = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_L, spec.PAD_A, spec.PAD_X
RUN1 = [L] * 6 + [0] * 4 + [L | U] * 70                         # L twice, held: the run, driven (a thumb's lengths)
AGAIN = lambda held: [held | L] * 6 + [held] * 4 + [U | L] * 60  # L, let go, L held: the run again, driven
FIX = {                                                          # (name, pads, should it change?)
    "run -> boxer stood 40 frames -> run":          (RUN1 + [U] * 4 + [L] * 40 + [0] * 4 + AGAIN(0), True),
    "run -> boxer stepping in 40 frames -> run":    (RUN1 + [U] * 4 + [L | U] * 40 + [U] * 4 + AGAIN(U), True),
    "run -> boxer stepping back -> run":            (RUN1 + [U] * 4 + [L | D] * 40 + [D] * 4 + AGAIN(D), True),
    "(no thumb's) L let go ONE frame each way: run -> boxer stood -> run":
                                                    (RUN1 + [U] + [L] * 20 + [0] + [L] * 6 + [0] * 3 + [L | U] * 60, True),
    "run -> tank 20 frames -> run":                 (RUN1 + [U] * 20 + AGAIN(U), None),
    "stand -> run":                                 ([0] * 40 + AGAIN(0), None),
    "walk -> run":                                  ([U] * 40 + AGAIN(U), None),
    "a run, held, no change":                       (RUN1 + [L | U] * 60, False),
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
        rows.append((float(np.hypot(g.cell("px") - x0, g.cell("pz") - z0)) / 65536 * 60, g.cell("f_spd") / 65536 * 60,
                     g.cell("px"), g.cell("pz"), g.cell("f_vx"), g.cell("f_vz"), g.cell("f_sty"), g.cell("f_frun"), g.cell("f_spd")))
    return np.array(rows, dtype=np.float64)


def pogo(cart, on, off):
    """test_the_pogo_holds_at_his_pace_and_not_slower's own pads: the most frames off the floor in 600"""
    g = T._palace_bot(cart)
    for p_ in [L] * 4 + [0] * 4 + [L] * 12 + [L | U] * 30 + [L | U | A] * 3 + [L | U] * 10:
        g.step(p_)
    best = cur = 0
    for i in range(600):
        g.d[g.syms["p_hp"]] = 140
        g.step(L | U | (X if i % (on + off) < on else 0))
        cur = cur + 1 if g.cell("f_py") > 0 else 0
        best = max(best, cur)
    return best


def main():
    gpu.SENSE_ONLY = True
    base, cand = sys.argv[1:3]
    for name, (pads, changes) in FIX.items():
        a, b = play(base, pads), play(cand, pads)
        same = np.array_equal(a[:, 2:], b[:, 2:])
        diff = np.flatnonzero(np.any(a[:, 2:] != b[:, 2:], axis=1))
        print(f"{name}: {'IDENTICAL' if same else f'parts at frame {diff[0]} of {len(pads)}'}"
              + ("" if changes is None else ("  (meant to change)" if changes else "  (meant to be identical)"))
              + ("" if changes is None or same == (not changes) else "   <-- NOT AS MEANT"))
        on = np.flatnonzero((a[1:, 7] == 1) & (a[:-1, 7] == 0)) + 1
        if len(on):
            i = int(on[-1])
            for tag, r in (("  as it is", a), ("  fresh   ", b)):
                gone = float(np.hypot(r[min(i + 59, len(r) - 1), 2] - r[i - 1, 2], r[min(i + 59, len(r) - 1), 3] - r[i - 1, 3])) / 65536
                print(f"{tag}: before {r[i-3:i, 0].mean():5.2f} | pace before {r[i-1, 1]:5.2f} -> at entry {r[i, 1]:5.2f}"
                      f" | ground, the run's first 8 {' '.join(f'{x:4.1f}' for x in r[i:i+8, 0])} | biggest jump a frame"
                      f" {np.abs(np.diff(r[i-1:i+12, 0])).max():4.1f} | a second on {gone:5.2f} units")
    print("the pogo (test_the_pogo_holds_at_his_pace_and_not_slower: 600, 600, 600 and < 60)")
    for tag, cart in (("  as it is", base), ("  fresh   ", cand)):
        print(f"{tag}: {[pogo(cart, 7, 5), pogo(cart, 5, 4), pogo(cart, 6, 6), pogo(cart, 12, 12)]}")


if __name__ == "__main__":
    main()
