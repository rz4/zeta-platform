#!/usr/bin/env python3
"""gen_lamp.py -- writes carts/witness/lamp.zol: spec.LIGHT_TAB's witness.

THE LIGHT IS A TABLE, AND IT STAYS WHERE IT IS. Two lit spheres stand
side by side and turn, one each way, three degrees a frame. The table
the cart wrote says: a warm lamp low on the right, a dimmer one high on
the left, and a floor of ambient. Neither sphere's lit side moves --
each corner's normal is turned by its body's heading before it picks
its level, so the lamp is the room's and not the ball's.

What a machine has to get right for the picture to match:

  THE TABLE IS USED       two lamps and a floor are not a cosine from one
                          direction; read as LIGHT_DIR the spheres are
                          lit from somewhere else entirely
  THE NORMAL IS TURNED    by the heading, with the object's own sine.
                          Unturned, each sphere's light would ride round
                          with it and the terminators would sweep.
  THE CUT TO EIGHT BITS   top three of x, three of y, two of z, of the
                          TURNED normal -- one bit out and a band of
                          corners takes its neighbour cell's level.
  THE BYTE                which of a word's four, and the clamp at 32:
                          the table holds bytes above it on purpose.

Run me after changing anything: python3 carts/witness/gen_lamp.py
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()                 # sibling generators, wherever they live

from zeta import spec                                 # noqa: E402
from zeta.forge import ONE, Cart, Mesh, Table         # noqa: E402

RINGS, SEGS = 10, 14
BASE = 0xC83030                    # the face colour both spheres wear
# AMB 5 left the far side at a sixteenth and the lit ball read as a hole
# in the panel for half of every turn. 9 keeps the shape visible while
# still being unmistakably the dark side; AMB + DIF over LIGHT_FULL on
# purpose, so the lit face saturates and the clamp does the rest.
AMB, DIF = 9, 27                   # (unused by the table; kept for LIGHT_DIR)


def sphere():
    """Latitude and longitude. Returns (verts, faces, normals) where a
    normal IS the vertex position scaled to 127 -- which is what makes a
    sphere the right shape to prove this on: its normals are exact, so
    anything that looks wrong is the lighting and not the mesh."""
    verts, norms = [], []
    for r in range(RINGS + 1):
        phi = math.pi * r / RINGS
        for sgi in range(SEGS):
            th = 2 * math.pi * sgi / SEGS
            nx = math.sin(phi) * math.sin(th)
            ny = math.cos(phi)
            nz = math.sin(phi) * math.cos(th)
            verts += [int(nx * ONE), int(ny * ONE), int(nz * ONE)]
            norms.append(pack(nx, ny, nz))
            if r in (0, RINGS):        # the poles are one point, once
                break
    faces = []

    def vid(r, sgi):
        if r == 0:
            return 0
        if r == RINGS:
            return 1 + (RINGS - 1) * SEGS
        return 1 + (r - 1) * SEGS + (sgi % SEGS)

    for r in range(RINGS):
        for sgi in range(SEGS):
            a, b = vid(r, sgi), vid(r, sgi + 1)
            c, d = vid(r + 1, sgi), vid(r + 1, sgi + 1)
            if r == 0:
                faces.append((a, d, c, BASE))
            elif r == RINGS - 1:
                faces.append((a, b, c, BASE))
            else:
                faces += [(a, b, c, BASE), (b, d, c, BASE)]
    return verts, faces, norms


def pack(x, y, z):
    """A unit vector as 8:8:8 signed, 127 to the unit. NOT 128 -- a
    signed byte cannot hold it, and 128 reads back as -128, which turns
    a surface facing the light into one facing away."""
    def b(v):
        return max(-127, min(127, int(round(v * 127)))) & 0xFF
    return (b(x) << 16) | (b(y) << 8) | b(z)


def cell_normal(idx):
    """The middle of the cell a byte of normal names, as a unit vector."""
    def s(v, bits):
        return v - (1 << bits) if v >= 1 << (bits - 1) else v
    x = s(idx >> 5, 3) * 32 + 16
    y = s((idx >> 2) & 7, 3) * 32 + 16
    z = s(idx & 3, 2) * 64 + 32
    n = math.sqrt(x * x + y * y + z * z)
    return x / n, y / n, z / n


def table():
    """Two lamps and a floor. Deliberately not a thing LIGHT_DIR can say."""
    lamps = [((0.8, -0.3, -0.5), 34), ((-0.6, 0.7, -0.3), 14)]
    out = []
    for idx in range(256):
        n = cell_normal(idx)
        lv = 5.0
        for d, gain in lamps:
            ln = math.sqrt(sum(c * c for c in d))
            lv += gain * max(0.0, sum(a * b / ln for a, b in zip(n, d)))
        out.append(max(0, min(40, int(round(lv)))))     # some past 32: the clamp
    return [out[4 * w] | out[4 * w + 1] << 8 | out[4 * w + 2] << 16
            | out[4 * w + 3] << 24 for w in range(spec.LIGHT_TAB_WORDS)]


def main():
    cart = Cart("lamp")
    verts, faces, norms = sphere()
    ball = cart.data(Mesh(verts, faces, colors=norms), "ball")
    tab = cart.data(Table(table()), "light")

    ang = cart.var("ang")
    p = cart.program()
    p.addi(ang, 9).load(ang).push(1023).emit("and").store(ang)
    p.set(spec.LIGHT_TAB, int(tab))
    # LIGHT_DIR is set too, and pointed the other way: a machine that
    # ignored the table would light the far side
    p.set(spec.LIGHT_DIR, 0x810000)
    p.set(spec.LIGHT_AMB, 4)
    p.set(spec.LIGHT_DIF, 30)

    n = cart.var("n")
    p.set(n, 0)
    lit = (Mesh(verts, faces, colors=norms).flags
           & ~spec.OBJ_GOURAUD) | spec.OBJ_LIT
    p.object(n, int(ball), int(-1.35 * ONE), 0, int(5.0 * ONE),
             [f"load {int(ang)}"], lit)
    p.object(n, int(ball), int(1.35 * ONE), 0, int(5.0 * ONE),
             ["push 1024", f"load {int(ang)}", "sub", "push 1023", "and"], lit)
    p.load(n).store(spec.OL_BASE)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "lamp.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
