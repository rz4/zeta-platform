"""LENS (games/tnd/docs/TND-LENS.md, section 5): the spring drawn in only along its line (TND_SEAM_IN) -- paired
fixtures, and the walls.

    python3 games/tnd/measure/lens_seam_in.py BASE.zol CANDIDATE.zol

The same pads on both carts, nobody in the way. For each fixture, over the frames after the change: the lens's largest
jump a frame RELATIVE TO HIM (units); his largest step across the glass a frame (px: 160 + 256 tan of his bearing off
the lens's axis); how many of those steps reverse the one before; whether the two carts' lenses are IDENTICAL; and two
safety counts on the candidate (and the base, for comparison): frames the lens stands inside a structure's box (the
nearest rows' raw bounds, park_slots, under its top), and -- where he walked into a wall to begin -- frames the lens
is nearer the wall than the street allows it (0.15; the wall is placed 0.6 past where his centre was stopped)."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

U, D, L, A, LT, RT, X = spec.PAD_UP, spec.PAD_DOWN, spec.PAD_L, spec.PAD_A, spec.PAD_LEFT, spec.PAD_RIGHT, spec.PAD_X
RUN = [L] * 6 + [0] * 4 + [L | U] * 70                          # L twice, held: the run, driven
WALL = [U] * 420                                               # walked into the wall ahead, and held there
FIX = {                                                          # (lead, after, a wall in the lead?)
    "run -> tank (L let go)":                (RUN, [U] * 40, False),
    "run -> tank, turning":                  (RUN, [U | RT] * 40, False),
    "run turning -> tank turning":           (RUN[:-30] + [L | U | LT] * 30, [U | LT] * 40, False),
    "run, a jump, the landing":              (RUN, [L | U | A] * 4 + [L | U] * 60, False),
    "walk -> run":                           ([U] * 40, [U | L] * 8 + [U] * 6 + [U | L] * 60, False),
    "boxer stepping, then a jab":            ([L | U] * 30, [L | U | X] * 4 + [L | U] * 40, False),
    "standing":                              ([0] * 40, [0] * 40, False),
    "tank, turning on the spot":             ([0] * 40, [LT] * 60, False),
    "into the wall, then turning":           (WALL, [LT] * 90, True),
    "into the wall, run along it":           (WALL, [LT] * 30 + [L] * 6 + [0] * 4 + [L | U] * 40 + [U] * 30, True),
    "backed into the wall, then turning":    ([D] * 420, [RT] * 90, True),
    "into the wall, run -> tank turning":    (WALL, [RT] * 40 + RUN[:30] + [U | RT] * 40, True),
}


def s32(v):
    return v - (1 << 32) if v >= 1 << 31 else v


def play(cart, lead, after, wall):
    g = T._palace_bot(cart)
    for k in range(7):
        g.d[g.syms[f"e{k}_st"]] = 0
    rows, track = [], []
    slots = g.syms["park_slots"]                 # (8 slots of 10 words: gen_tnd PARK_NS, PARK_SW)
    for q in lead + after:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        d = g.d
        cx, cy, cz = s32(d[spec.CAM_X]) / 65536, s32(d[spec.CAM_Y]) / 65536, s32(d[spec.CAM_Z]) / 65536
        px, pz = s32(g.cell("px")) / 65536, s32(g.cell("pz")) / 65536
        a = (d[spec.CAM_YAW] & 1023) * 2 * math.pi / 1024
        fx, fz = -math.sin(a), math.cos(a)
        rx, rz = px - cx, pz - cz
        fwd, side = rx * fx + rz * fz, rx * fz - rz * fx
        gx = 160 + 256 * side / fwd if fwd > 0.05 else float("nan")
        inside = 0
        for s_ in range(8):
            b = [s32(d[slots + s_ * 10 + f]) / 65536 for f in range(10)]
            if b[0] < cx < b[1] and b[2] < cz < b[3] and cy < b[8]:
                inside = 1
        rows.append((cx - px, cz - pz, gx, inside, cx, cz, d[spec.CAM_X], d[spec.CAM_Z], d[spec.CAM_YAW], d[spec.CAM_Y]))
        track.append((px, pz))
    near = None
    if wall:                                    # the wall: where his centre was stopped, along the way he was going
        (x0, z0), (x1, z1), (x2, z2) = track[len(lead) - 400], track[len(lead) - 380], track[len(lead) - 1]
        ax = 0 if abs(x1 - x0) > abs(z1 - z0) else 1
        sgn = 1 if (x1 - x0, z1 - z0)[ax] > 0 else -1
        plane = (x2, z2)[ax] + sgn * 0.6
        near = [int(((r[4], r[5])[ax] - plane) * sgn > -0.15) for r in rows]
    return rows, near, len(lead)


def main():
    gpu.SENSE_ONLY = True
    for name, (lead, after, wall) in FIX.items():
        out = {}
        for tag, cart in (("as it is", sys.argv[1]), ("seam in ", sys.argv[2])):
            out[tag] = play(cart, lead, after, wall)
        print(name + ("  IDENTICAL lens" if [r[6:] for r in out["as it is"][0]] == [r[6:] for r in out["seam in "][0]] else ""))
        for tag, (rows, near, i) in out.items():
            w = rows[i - 2:]
            lens = max(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(w, w[1:]))
            st = [b[2] - a[2] for a, b in zip(w, w[1:]) if b[2] == b[2] and a[2] == a[2]]
            rev = sum(1 for a, b in zip(st, st[1:]) if a * b < 0 and abs(a) > 1 and abs(b) > 1)
            print(f"  {tag}: lens's largest jump about him {lens:5.2f} units | his largest step across the glass {max(map(abs, st)):5.1f} px"
                  f" | reversals over 1 px {rev:2d} | in a structure {sum(r[3] for r in rows):3d} frames"
                  + (f" | nearer the wall than 0.15: {sum(near):3d} frames (after the lead {sum(near[i:]):3d})" if near else ""))


if __name__ == "__main__":
    main()
