"""K3 (games/tnd/docs/TND-INCARNATION.md): his approach in the body's send -- paired fixtures.

    python3 games/tnd/measure/k3_drive.py BASE.zol CANDIDATE.zol

One body before him, standing, hard to put down; the same pads on both carts. How far the body went from where it
stood (units), his ground a frame at the blow (units a second), what it had left."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, L, X, Y = spec.PAD_UP, spec.PAD_L, spec.PAD_X, spec.PAD_Y
FIX = {                                     # (how far off it stands, the pads)
    "a jab from a stand":                    (1.1, [0] * 6 + [X] * 3 + [0] * 50),
    "a boxer's jab from a stand":            (1.1, [L] * 6 + [L | X] * 3 + [L] * 50),
    "a boxer's jab stepping in":             (2.6, [L | U] * 14 + [L | U | X] * 3 + [L] * 50),
    "a boxer's jab stepping in, longer":     (3.4, [L | U] * 24 + [L | U | X] * 3 + [L] * 50),
    "a walking tank's jab":                  (2.2, [U] * 14 + [U | X] * 3 + [0] * 50),
    "a boxer's Y stepping in":               (2.6, [L | U] * 10 + [L | U | Y] * 3 + [L] * 60),
    "three boxer's jabs stepping in":        (2.6, [L | U] * 14 + ([L | U | X] * 4 + [L | U] * 8) * 3 + [L] * 40),
}


def play(cart, far, pads):
    y, g = T._before_him(cart, hp=100000)
    T.Y13._stand(y, 0, 0.0, far)
    for _ in range(3):
        g.step(0)
    b0, hp0, at, hits = y.body(0), g.cell("e0_hp"), None, 0
    was = hp0
    for q in pads:
        x0, z0 = g.cell("px"), g.cell("pz")
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        if g.cell("e0_hp") < was:
            hits += 1
            was = g.cell("e0_hp")
            if at is None:
                at = float(np.hypot(g.cell("px") - x0, g.cell("pz") - z0)) / 65536 * 60
    b1 = y.body(0)
    return hits, at, float(np.hypot(b1[0] - b0[0], b1[1] - b0[1])), hp0 - g.cell("e0_hp")


def main():
    gpu.SENSE_ONLY = True
    for name, (far, pads) in FIX.items():
        print(name)
        for tag, cart in (("  as it is", sys.argv[1]), ("  driven   ", sys.argv[2])):
            hits, at, went, took = play(cart, far, pads)
            print(f"{tag}: landed {hits}" + (f", his ground at the first {at:4.1f} | the body went {went:5.2f} units | took {took}" if hits else " (missed)"))


if __name__ == "__main__":
    main()
