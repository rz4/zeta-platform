"""run_air_timing.py -- when in the run's jump X / Y is pressed, where he comes down and where the yellow mark said
he would (k4_lab start states; nothing in the game changed). Also the flip and the handspring's steering.

    PYTHONPATH=$PWD python3 games/tnd/measure/run_air_timing.py CART.zol OUT.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402
import run_air_lab as RL                                       # noqa: E402

L, U, LT, A, X, Y, B = K.L, K.U, K.LT, K.A, K.X, K.Y, K.B


def main():
    cart, outp = sys.argv[1:3]
    lab = K.Lab(cart)
    blob = lab.start("air_lab")
    out = {}
    base = [L | U | A] * 8 + [L | U] * 30
    tr, _ = RL.play(lab, blob, base, 30)
    i0, j0 = RL.flight(tr, 0)
    plain = tr[j0 - 1, :2]
    out["plain"] = dict(takeoff=int(i0), land=int(j0), land_uv=[round(float(c), 2) for c in plain])
    for name, btn in (("X_dive", X), ("Y_lance", Y)):
        rows = []
        for k in range(2, 17, 2):
            pads = [q | (btn if k <= f < k + 3 else 0) for f, q in enumerate(base)]
            tr, _ = RL.play(lab, blob, pads, 30)
            i, j = RL.flight(tr, 0)
            sp_ = np.flatnonzero((tr[:, 13] > 0) | (tr[:, 14] != 0))
            if btn == X and len(sp_):
                j = int(sp_[0])                                # (the dive's landing: the handspring's first frame)
            land = tr[j - 1, :2]
            mk = tr[k, 7:9] if tr[k, 9] else None
            rows.append(dict(press_frame=k, frames_aloft=int(j - i), short_of_plain=round(float(plain[1] - land[1]), 2),
                             mark_at_press_vs_landing=round(float(math.hypot(*(mk - land))), 2) if mk is not None else None,
                             next_flight=len(RL.flights(tr)) > 1, sprang=bool((tr[:, 13] > 0).any()),
                             burst=int(np.abs(tr[:, 14]).max())))
        out[name] = rows
        print(name, rows, flush=True)
    # (B tapped at frame k: see run_air_over.py's `when` -- the bullet cells did not hold the round's end here)
    # the flip (A again) and the handspring: what the pad does there
    flips = {}
    for name, held in (("Up", L | U), ("none", L), ("Left", L | LT), ("Up+Left", L | U | LT), ("gun+Left", L | B | LT)):
        pads = [L | U | A] * 8 + [L | U] * 4 + [L | U | A] * 3 + [held] * 60
        tr, _ = RL.play(lab, blob, pads, 20)
        fl = RL.flights(tr)
        a, b = fl[0][0], fl[-1][1]
        flips[name] = dict(frames=int(b - a), land_uv=[round(float(c), 2) for c in tr[b - 1, :2]])
    ref = np.array(flips["Up"]["land_uv"])
    for v in flips.values():
        v["off_from_Up"] = [round(float(c), 2) for c in np.array(v["land_uv"]) - ref]
    out["flip"] = flips
    print("flip", flips, flush=True)
    hs = {}
    for name, held in (("Up", L | U), ("Left", L | LT), ("Up+Left", L | U | LT), ("none", L)):
        # X at frame 10 of the jump: dive -> handspring; then the pad held through the spring's flight
        pads = [L | U | A] * 8 + [L | U] * 2 + [L | U | X] * 3 + [L | U] * 2 + [held] * 50
        tr, _ = RL.play(lab, blob, pads, 20)
        fl = RL.flights(tr)
        sp_ = np.flatnonzero(tr[:, 13] > 0)
        if not len(sp_):
            hs[name] = dict(sprang=False)
            continue
        a, b = int(sp_[0]), fl[0][1]
        hs[name] = dict(flights=len(fl), spring_frames=int(b - a), spring_peak=round(float(tr[a:b, 2].max()), 2),
                        spring_len=round(float(math.hypot(*(tr[b - 1, :2] - tr[a - 1, :2]))), 2),
                        land_uv=[round(float(c), 2) for c in tr[b - 1, :2]])
    out["handspring"] = hs
    print("handspring", hs, flush=True)
    Path(outp).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
