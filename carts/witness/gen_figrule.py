#!/usr/bin/env python3
"""gen_figrule.py -- writes carts/witness/figrule.zol: what spec.OBJ_FIGURE and spec.OBJ_PART REFUSE, and a lit part.

THE RULE'S EDGES. Two pages and 135 part records go to the far memory in the first frame. Then every frame lists

    P   A PART WITH NO BODY: the list's first record carries the part bit and nothing stands before it in this frame.
        It draws nothing. (A machine that remembers the last frame's body would hang it off the last figure.)
    L   A LIT FIGURE: a body that turns, and two lit parts. A lit corner's normal is turned by the heading, and a part's
        heading is its own yaw and its body's, added: as the figure turns, the lit side of both parts stays to the lamp.
    N   a figure whose second record is NO PART (the bit is clear): the first and third are drawn, the second is not.
    M   a figure of 130 parts in a row. The frame's 127th part is the last one drawn: the three at the row's end, which
        are larger and red, never appear.

The lamp is a table (spec.LIGHT_TAB) that tells directions well apart.

Run me after changing anything: python3 carts/witness/gen_figrule.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()

from zeta import spec                                    # noqa: E402
from zeta.forge import ONE, Cart, Mesh, Table            # noqa: E402
from gen_cube import cube_mesh                           # noqa: E402

SLOT = 60
RECS = (SLOT + 2) * spec.PAGE_WORDS
PART = spec.OBJ_PART | spec.OBJ_CULL


def run(slot):
    return spec.PAGE_TAG << 24 | 1 << 16 | slot


def page(words, nv, nf):
    out = [nv | nf << 9 | 511 << 18] + list(words)
    return out + [0] * (spec.PAGE_WORDS - len(out))


def lit_cube():
    """the cube with a normal at every corner (the corner word of a lit mesh): out from the middle"""
    cv, cf = cube_mesh()
    n = []
    for i in range(0, len(cv), 3):
        x, y, z = cv[i], cv[i + 1] - ONE // 2, cv[i + 2]
        m = max(abs(x), abs(y), abs(z)) or 1
        n.append(((x * 100 // m) & 0xFF) << 16 | ((y * 100 // m) & 0xFF) << 8 | ((z * 100 // m) & 0xFF))
    f = [w for a, b, c, rgb in cf for w in (a | b << 10 | c << 20, 0xC0C0C0)]
    return page([v & 0xFFFFFFFF for v in cv] + n + f, len(cv) // 3, len(cf))


def rec(slot, x, y, z, ang, flags):
    return [run(slot), int(x * ONE) & 0xFFFFFFFF, int(y * ONE) & 0xFFFFFFFF, int(z * ONE) & 0xFFFFFFFF, ang, flags]


def main():
    cart = Cart("figrule")
    cv, cf = cube_mesh()
    box = Mesh(cv, cf)
    bw = box.words()
    LIT = PART | spec.OBJ_LIT | spec.OBJ_GOURAUD
    recs = []
    at = {}
    at["L"] = len(recs) // 6
    recs += rec(SLOT + 1, -0.7, 0, 0, 0, LIT) + rec(SLOT + 1, 0.7, 0, 0, 256, LIT)
    at["N"] = len(recs) // 6
    recs += rec(SLOT, -0.8, 0, 0, 100, PART) + rec(SLOT, 0, 0, 0, 0, spec.OBJ_CULL) + rec(SLOT, 0.8, 0, 0, 300, PART)
    at["M"] = len(recs) // 6
    for k in range(130):
        s = 1.0 if k < 127 else 3.0                       # (the three past the limit stand out, should they ever be drawn)
        recs += rec(SLOT, (k % 26 - 12.5) * 0.45 * s / s, (k // 26) * 0.5 + (2.0 if k >= 127 else 0.0), 0, (k * 37) & 1023, PART)
    far = cart.data(Table(page(bw[2:], bw[0], bw[1]) + lit_cube() + recs), "far")
    figs = {k: cart.data(Table([n, RECS + 6 * at[k]]), "fig" + k) for k, n in (("L", 2), ("N", 3), ("M", 130))}
    lamp = cart.data(Table([sum((((4 * w + b) * 5) % (spec.LIGHT_FULL + 1)) << (8 * b) for b in range(4)) for w in range(spec.LIGHT_TAB_WORDS)]), "lamp")
    m_box = cart.data(box, "box")
    t, boot, nobj = cart.var("t"), cart.var("boot"), cart.var("n")

    p = cart.program()
    p.addi(t, 1)
    go, done = p.label("go"), p.label("done")
    p.load(boot).emit(f"jz {go}_send", f"jmp {go}")
    p.mark(f"{go}_send")
    p.push32(SLOT * spec.PAGE_WORDS).store(spec.FAR_ADDR)
    p.set(spec.FAR_DMEM, int(far)).set(spec.FAR_LEN, 2 * spec.PAGE_WORDS + len(recs)).set(spec.FAR_GO, spec.FAR_STORE)
    p.set(boot, 1).set(spec.OL_BASE, 0)
    p.emit(f"jmp {done}")
    p.mark(go)
    p.set(spec.LIGHT_TAB, int(lamp))
    p.set(nobj, 0)
    T = f"load {int(t)}"
    # P: a part, first in the list -- no body before it
    p.object(nobj, lambda q: q.push32(run(SLOT)), int(0.5 * ONE), int(1.5 * ONE), int(0.5 * ONE), 77, PART)
    # L: the lit figure, turning
    p.object(nobj, int(figs["L"]), int(-2.2 * ONE), int(-1.6 * ONE), int(6 * ONE),
             [T, "push 13", "mul", "push 1023", "and"], spec.OBJ_FIGURE)
    # N: the figure with a record that is no part
    p.object(nobj, int(figs["N"]), int(2.2 * ONE), int(-1.6 * ONE), int(6 * ONE),
             [T, "push 5", "mul", "push 1023", "and"], spec.OBJ_FIGURE)
    # M: 130 parts
    p.object(nobj, int(figs["M"]), 0, int(0.2 * ONE), int(14 * ONE),
             [T, "push 2", "mul", "push 63", "and", "push 32", "sub", "push 1023", "and"], spec.OBJ_FIGURE)
    # an ordinary box last, so the list's places are plain to see
    p.object(nobj, int(m_box), 0, int(-2.6 * ONE), int(7 * ONE), [T, "push 9", "mul", "push 1023", "and"], box.flags)
    p.load(nobj).store(spec.OL_BASE)
    p.mark(done)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "figrule.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
