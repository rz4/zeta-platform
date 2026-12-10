"""run_air_over.py -- two things the tape showed, staged in the lab (nothing in the game changed):

  over    he hangs over a body (a jump, the flip, Down held so the flip carries a seventh of his pace) and comes down on
          it with Y (the lance) or X (the slam); and the same from a plain jump with no pace (none held from take-off)
  when    a body stood where the plain jump lands; B tapped at frame k of the flight -- does the round meet it?
          (the round goes to the yellow mark as it is at the press)

    PYTHONPATH=$PWD python3 games/tnd/measure/run_air_over.py CART.zol OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402
import run_air_lab as RL                                       # noqa: E402

L, U, D, A, X, Y, B = K.L, K.U, K.D, K.A, K.X, K.Y, K.B


def with_body(lab, u, v):
    sc = dict(K.SCEN["air_lab"])
    sc["bodies"] = [RL.FAR, (3, u, v, 9)]
    K.SCEN["_o"] = sc
    return lab.start("_o")


def main():
    cart, outp = sys.argv[1:3]
    lab = K.Lab(cart)
    blob = lab.start("air_lab")
    out = {}
    # where the hover comes down with nothing pressed
    hover = [L | U | A] * 8 + [L | U] * 4 + [L | U | A] * 3 + [L | D] * 14
    tr, _ = RL.play(lab, blob, hover + [L | D] * 40, 10)
    top = int(np.argmax(tr[:, 2]))
    spot = tr[top, :2]
    out["hover_spot"] = [round(float(c), 2) for c in spot]
    rows = []
    for name, btn in (("lance Y", Y), ("slam X", X), ("nothing", 0)):
        for du, dv in ((0, 0), (0, 0.5), (0, -0.5), (0.5, 0), (0, 1.0)):
            b = with_body(lab, float(spot[0]) + du, float(spot[1]) + dv)
            pads = hover + [L | D | btn] * 3 + [L | D] * 40
            tr, hp = RL.play(lab, b, pads, 20, watch=(3,))
            fl = RL.flights(tr)
            rows.append(dict(press=name, body_off=[du, dv], struck=bool((hp[:, 0] < 9).any()), lost=int(9 - hp[:, 0].min()),
                             land_uv=[round(float(c), 2) for c in tr[fl[0][1] - 1, :2]] if fl else None))
            print(rows[-1], flush=True)
    out["over"] = rows
    # B tapped at frame k of a plain A8 jump with Up held; a body on the true landing
    base = [L | U | A] * 8 + [L | U] * 30
    tr, _ = RL.play(lab, blob, base, 10)
    i, j = RL.flight(tr, 0)
    land = tr[j - 1, :2]
    rows = []
    for k in range(1, 19, 1):
        b = with_body(lab, float(land[0]), float(land[1]))
        pads = [q | (B if k <= f < k + 3 else 0) for f, q in enumerate(base)]
        tr2, hp = RL.play(lab, b, pads, 10, watch=(3,))
        rows.append(dict(press_frame=k, struck=bool((hp[:, 0] < 9).any())))
    out["when"] = dict(landing=[round(float(c), 2) for c in land], takeoff_frame=int(i), landing_frame=int(j), rows=rows)
    print("when", [(r["press_frame"], r["struck"]) for r in rows], flush=True)
    Path(outp).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
