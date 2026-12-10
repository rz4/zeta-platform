"""run_air_onmark.py -- a body stood ON the yellow mark as it shows the frame before he presses: X (the dive), Y (the
lance) or B (a round) pressed at frame k of the run's plain jump (A 8 frames, Up held). Is it struck? This is the
player's own way to aim from the air: put the mark on a body, press. (k4_lab start states; nothing changed.)

    PYTHONPATH=$PWD python3 games/tnd/measure/run_air_onmark.py CART.zol OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402
import run_air_lab as RL                                       # noqa: E402

L, U, A, X, Y, B = K.L, K.U, K.A, K.X, K.Y, K.B


def main():
    cart, outp = sys.argv[1:3]
    lab = K.Lab(cart)
    blob = lab.start("air_lab")
    base = [L | U | A] * 8 + [L | U] * 40
    tr, _ = RL.play(lab, blob, base, 10)
    out = {}
    for name, btn in (("X dive", X), ("Y lance", Y), ("B round", B)):
        rows = []
        for k in range(2, 17, 2):
            mu, mv = float(tr[k - 1, 7]), float(tr[k - 1, 8])
            sc = dict(K.SCEN["air_lab"])
            sc["bodies"] = [RL.FAR, (3, mu, mv, 9)]
            K.SCEN["_m"] = sc
            b = lab.start("_m")
            pads = [q | (btn if k <= f < k + 3 else 0) for f, q in enumerate(base)]
            tr2, hp = RL.play(lab, b, pads, 10, watch=(3,))
            rows.append(dict(press_frame=k, mark=[round(mu, 2), round(mv, 2)], struck=bool((hp[:, 0] < 9).any())))
        out[name] = rows
        print(name, [(r["press_frame"], r["struck"]) for r in rows], flush=True)
    Path(outp).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
