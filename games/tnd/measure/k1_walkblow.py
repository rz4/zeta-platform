"""K1 (games/tnd/docs/TND-INCARNATION.md): the walk carried into a tank blow -- paired fixtures.

    python3 games/tnd/measure/k1_walkblow.py BASE.zol CANDIDATE.zol

The same pads on both carts, nobody in the way: his ground a frame (units a second) over the blow's first frames,
the lowest of them, and how far the whole blow took him."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import k1b_runcarry as K                                       # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, D, X, Y, B = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_X, spec.PAD_Y, spec.PAD_B
FIX = {
    "walk, then a jab (X)":            ([U] * 40, [U | X] * 3 + [U] * 3 + [0] * 34),
    "walk, a jab, the pad let go":     ([U] * 40, [X] * 3 + [0] * 37),
    "stand, a jab":                    ([0] * 40, [X] * 3 + [0] * 37),
    "walk back, a jab":                ([D] * 40, [D | X] * 3 + [0] * 37),
    "walk, then Y":                    ([U] * 40, [U | Y] * 3 + [0] * 57),
    "walk, three jabs":                ([U] * 40, ([U | X] * 4 + [U] * 8) * 3 + [0] * 30),
    "walk, then the gun (B)":          ([U] * 40, [U | B] * 3 + [0] * 37),
    "into the wall, a jab":            ([U] * 420, [U | X] * 3 + [0] * 37),
}


def main():
    gpu.SENSE_ONLY = True
    for name, (lead, blow) in FIX.items():
        print(name)
        for tag, cart in (("  as it is", sys.argv[1]), ("  carried ", sys.argv[2])):
            v, run, pos = K.play(cart, lead + blow)
            i = len(lead)
            print(f"{tag}: before {v[i-3:i].mean():5.2f} | the blow's first 10: {' '.join(f'{x:4.1f}' for x in v[i:i+10])} | lowest of 6 {v[i+1:i+7].min():5.2f}"
                  f" | the blow took him {float(np.hypot(*(pos[-1] - pos[i - 1]))):5.2f} units | ends ({pos[-1][0]:.2f}, {pos[-1][1]:.2f})")


if __name__ == "__main__":
    main()
