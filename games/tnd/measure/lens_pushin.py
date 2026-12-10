"""LENS L4 (games/tnd/docs/TND-LENS.md, section 6): a landed blow pushes the lens in toward the contact instead of
shaking it along the world's x (TND_PUSHIN) -- paired fixtures.

    python3 games/tnd/measure/lens_pushin.py BASE.zol CANDIDATE.zol

One body a pace before him, standing, hard to put down; he faces +x, +z, -x or -z (the lens settled behind him for a
second first); a jab (X held 3 frames) and a hook (Y held 3). Over the frames the shake lasts: the lens's largest move
a frame RELATIVE TO HIM (units), how many of its moves reverse the one before, its largest move along the line from it
to the body (+ toward) and across it, and the largest step across the glass of HIM and of the BODY (px). Then a blow
landed with his back to a wall: the lens nearer the wall than the street allows (0.15) -- frames, base and candidate.
And a control: the same facings with no blow and the body out of reach (should be IDENTICAL)."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "games" / "tnd" / "tests"))
sys.path.insert(0, str(ROOT))
import test_tnd_style as T                                     # noqa: E402
from zeta import gpu, spec                                     # noqa: E402

X, Yb, D = spec.PAD_X, spec.PAD_Y, spec.PAD_DOWN
FACE = {"+x": 768, "+z": 0, "-x": 256, "-z": 512}             # (the cart's forward is (-sin, cos) of his yaw)


def s32(v):
    return v - (1 << 32) if v >= 1 << 31 else v


def glass(d, x, z):
    cx, cz = s32(d[spec.CAM_X]) / 65536, s32(d[spec.CAM_Z]) / 65536
    a = (d[spec.CAM_YAW] & 1023) * 2 * math.pi / 1024
    fx, fz = -math.sin(a), math.cos(a)
    rx, rz = x - cx, z - cz
    fwd, side = rx * fx + rz * fz, rx * fz - rz * fx
    return 160 + 256 * side / fwd if fwd > 0.05 else float("nan")


def play(cart, yaw, pads, back=0.0):
    y, g = T._before_him(cart, hp=100000)
    u0, v0, wall = 0.0, 0.0, None
    if back:                                    # (his back to the wall: walked back into it first)
        y.put(u0, v0, yaw)
        tr = []
        for _ in range(back):
            g.d[g.syms["p_hp"]] = 140
            g.step(D)
            tr.append((s32(g.cell("px")) / 65536, s32(g.cell("pz")) / 65536))
        (x0, z0), (x1, z1), (x2, z2) = tr[0], tr[20], tr[-1]
        ax = 0 if abs(x1 - x0) > abs(z1 - z0) else 1
        sgn = 1 if (x1 - x0, z1 - z0)[ax] > 0 else -1
        wall = (ax, sgn, (x2, z2)[ax] + sgn * 0.6)
        u0, v0 = y.uv()
    a = yaw * 2 * math.pi / 1024
    y.put(u0, v0, yaw)
    T.Y13._stand(y, 0, u0 - 6.0 * math.cos(a), v0 - 6.0 * math.sin(a))     # (behind him, out of reach, while the lens settles)
    for _ in range(60):
        g.d[g.syms["p_hp"]] = 140
        g.step(0)
    if pads is not None and any(pads):
        T.Y13._stand(y, 0, u0 + 1.1 * math.cos(a), v0 + 1.1 * math.sin(a))     # (then a pace before him; with no blow it stays away)
        g.d[g.syms["yard_dazed"]] = 90                                          # (dazed, it slips nothing: the hook lands)
    rows = []
    for q in pads:
        g.d[g.syms["p_hp"]] = 140
        g.step(q)
        d = g.d
        px, pz = s32(g.cell("px")) / 65536, s32(g.cell("pz")) / 65536
        bx, bz = s32(g.cell("e0_pos")) / 65536, s32(g.cell("e0_pos", 1)) / 65536
        cx, cz = s32(d[spec.CAM_X]) / 65536, s32(d[spec.CAM_Z]) / 65536
        rows.append(dict(o=(cx - px, cz - pz), c=(cx, cz), b=(bx, bz), p=(px, pz), shake=g.cell("f_shake"),
                         gh=glass(d, px, pz), gb=glass(d, bx, bz), hp=g.cell("e0_hp"), cam=(d[spec.CAM_X], d[spec.CAM_Z], d[spec.CAM_YAW])))
    if wall:
        ax, sgn, plane = wall
        return rows, sum(1 for r in rows if (r["c"][ax] - plane) * sgn > -0.15), round(min((plane - r["c"][ax]) * sgn for r in rows), 3)
    return rows


def summary(rows):
    on = [i for i, r in enumerate(rows) if r["shake"]]
    if not on:
        return None
    w = rows[max(on[0] - 1, 1) - 1:on[-1] + 2]
    mv = [(b["o"][0] - a["o"][0], b["o"][1] - a["o"][1]) for a, b in zip(w, w[1:])]
    lens = max(math.hypot(*m) for m in mv)
    rev = sum(1 for m0, m1 in zip(mv, mv[1:]) if m0[0] * m1[0] + m0[1] * m1[1] < 0 and math.hypot(*m0) > 0.01 and math.hypot(*m1) > 0.01)
    along, across = [], []
    for a, m in zip(w, mv):
        lx, lz = a["b"][0] - a["c"][0], a["b"][1] - a["c"][1]
        n = math.hypot(lx, lz) or 1
        along.append((m[0] * lx + m[1] * lz) / n)
        across.append(abs(m[0] * lz - m[1] * lx) / n)
    st = lambda k: max(abs(b[k] - a[k]) for a, b in zip(w, w[1:]) if a[k] == a[k] and b[k] == b[k])
    return (f"shake {len(on):2d} frames | lens's largest move about him {lens:5.3f} | reversing {rev:2d} of {len(mv) - 1:2d}"
            f" | along the line to the body {min(along):+5.3f}..{max(along):+5.3f}, across {max(across):5.3f}"
            f" | glass step: him {st('gh'):5.1f} px, the body {st('gb'):5.1f} px | took {rows[0]['hp'] - rows[-1]['hp']}")


def main():
    gpu.SENSE_ONLY = True
    base, cand = sys.argv[1:3]
    for blow, pads in (("a jab", [X] * 3 + [0] * 40), ("a hook", [Yb] * 3 + [0] * 50)):
        for face, yaw in FACE.items():
            print(f"{blow}, facing {face}")
            for tag, cart in (("  as it is", base), ("  push-in ", cand)):
                print(f"{tag}: {summary(play(cart, yaw, pads))}")
    for face, yaw in FACE.items():
        print(f"a hook, facing {face}, his back to a wall (walked back into it 300 frames)")
        for tag, cart in (("  as it is", base), ("  push-in ", cand)):
            rows, near, least = play(cart, yaw, [Yb] * 3 + [0] * 50, back=300)
            print(f"{tag}: {summary(rows)} | lens nearer the wall than 0.15: {near} frames (nearest {least})")
    for face, yaw in FACE.items():
        a, b = play(base, yaw, [0] * 40), play(cand, yaw, [0] * 40)
        print(f"no blow, facing {face}: {'IDENTICAL' if [r['cam'] for r in a] == [r['cam'] for r in b] else 'DIFFERS'}")


if __name__ == "__main__":
    main()
