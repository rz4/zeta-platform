"""run_air_lock.py -- the round from the run's air at a body that is NOT under the landing: unlocked (L held) against
locked (L+R held, the run with the gun up), B tapped at the jump's top; and the dive's reach when the body is beside
the line he jumps on. k4_lab start states; nothing in the game changed.

    PYTHONPATH=$PWD python3 games/tnd/measure/run_air_lock.py CART.zol OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k4_lab as K                                             # noqa: E402
import run_air_lab as RL                                       # noqa: E402

L, R, U, A, B = K.L, K.R, K.U, K.A, K.B


def main():
    cart, outp = sys.argv[1:3]
    lab = K.Lab(cart)
    out = []
    # the landing of the plain A8 jump from air_lab is at about (0, -1.6); bodies placed around and beyond it
    spots = [(0.0, -1.6), (0.0, 0.5), (0.0, 2.5), (1.5, -1.6), (2.5, -1.6), (2.0, 1.0), (-3.0, 2.0), (0.0, 5.0)]
    for sh, word in ((L, "unlocked"), (L | R, "locked (L+R)")):
        for (u, v) in spots:
            sc = dict(K.SCEN["air_lab"])
            sc["bodies"] = [RL.FAR, (3, u, v, 9)]
            K.SCEN["_l"] = sc
            b = lab.start("_l")
            # R pressed with the jump (the lock taken on the nearest), B tapped at frame 9 (the top)
            pads = [sh | U | A] * 8 + [sh | U] + [sh | U | B] * 3 + [sh | U] * 30
            tr, hp = RL.play(lab, b, pads, 30, watch=(3,))
            out.append(dict(mode=word, body=[u, v], struck=bool((hp[:, 0] < 9).any()), lost=int(9 - hp[:, 0].min())))
            print(out[-1], flush=True)
    Path(outp).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
