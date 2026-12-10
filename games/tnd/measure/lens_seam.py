"""LENS (games/tnd/docs/TND-LENS.md): the spring's snap-in at the kinetic changes -- paired fixtures.

    python3 games/tnd/measure/lens_seam.py BASE.zol CANDIDATE.zol

The same pads on both carts, nobody in the way: the lens's largest jump a frame RELATIVE TO HIM (units), and how far
his own place jumps across the glass in a frame (px, from the lens's pose: 160 + 256 tan of his bearing off its axis),
over the frames after the change."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, L, A, RT, X = spec.PAD_UP, spec.PAD_L, spec.PAD_A, spec.PAD_RIGHT, spec.PAD_X
RUN = [L] * 6 + [0] * 4 + [L | U] * 70                          # L twice, held: the run, driven
FIX = {
    "run -> tank (L let go)":            (RUN, [U] * 40),
    "run -> tank, turning":              (RUN, [U | RT] * 40),
    "run, a jump, the landing":          (RUN, [L | U | A] * 4 + [L | U] * 60),
    "walk -> run":                       ([U] * 40, [U | L] * 8 + [U] * 6 + [U | L] * 60),
    "boxer stepping, then a jab":        ([L | U] * 30, [L | U | X] * 4 + [L | U] * 40),
}


def s32(v):
    return v - (1 << 32) if v >= 1 << 31 else v


def play(cart, lead, after):
    g = T._palace_bot(cart)
    for k in range(7):
        g.d[g.syms[f"e{k}_st"]] = 0
    rows = []
    for q in lead + after:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        d = g.d
        cx, cz = s32(d[spec.CAM_X]) / 65536, s32(d[spec.CAM_Z]) / 65536
        px, pz = s32(g.cell("px")) / 65536, s32(g.cell("pz")) / 65536
        yaw = d[spec.CAM_YAW] & 1023
        a = yaw * 2 * math.pi / 1024
        fx, fz = -math.sin(a), math.cos(a)                # (the lens's forward, as the cart's sin_of has it)
        rx, rz = px - cx, pz - cz
        fwd = rx * fx + rz * fz
        side = rx * fz - rz * fx
        gx = 160 + 256 * side / fwd if fwd > 0.05 else float("nan")
        rows.append((cx - px, cz - pz, gx))
    return rows, len(lead)


def main():
    gpu.SENSE_ONLY = True
    for name, (lead, after) in FIX.items():
        print(name)
        for tag, cart in (("  as it is", sys.argv[1]), ("  seam in  ", sys.argv[2])):
            rows, i = play(cart, lead, after)
            w = rows[i - 2:i + 40]
            lens = max(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(w, w[1:]))
            glass = [abs(b[2] - a[2]) for a, b in zip(w, w[1:]) if b[2] == b[2] and a[2] == a[2]]
            print(f"{tag}: lens's largest jump about him {lens:5.2f} units a frame | his largest step across the glass {max(glass):5.1f} px")


if __name__ == "__main__":
    main()
