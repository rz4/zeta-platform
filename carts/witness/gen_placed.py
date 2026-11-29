#!/usr/bin/env python3
"""gen_placed.py -- writes carts/witness/placed.zol: spec.PLATE_BASE's witness.

PLATES, PLACED. One image 96 by 64, a depth to every pixel, sent to the
far memory in two frames and then drawn four ways each frame:

    A   whole, sliding across the glass and down it, so its rows cross
        the bands in every phase
    B   whole, hanging off the top left corner: rows above the glass are
        stepped over and columns left of it are not asked for
    C   its left half only, by a stride (48 wide, 96 from row to row),
        hanging off the bottom right
    D   whole, standing still where A passes: one plate tested against
        another
    then a count of six -- read as four -- and, one frame in eight, B
    wider than a plate may be: refused

The image: a frame, bars, and a hole that is CLEAR (bit 15); its depth
runs from near at the left to far at the right, so the tumbling box that
swims through the middle of the glass is in front of each plate on one
side and behind it on the other. The fog is on: the box takes it and the
plates do not. It is OUTLINED: an outline is drawn where a pixel's owner
differs from its neighbour's, and a plate's pixels are nobody's.

THE PICK watches a pixel plates cross. Its answers come back as numbers
in DMEM, so a second small box stands where they put it: a plate's depth
there, and nobody's name.

Run me after changing anything: python3 carts/witness/gen_placed.py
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

PW, PH = 96, 64
FAR_AT = 0x3FFE00                # the image crosses from bank 0 into bank 1


def rgb555(r, g, b):
    return ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)


def image():
    words = []
    for y in range(PH):
        for x in range(PW):
            z = 0x0200 + x * 0x0250                  # near at the left, far at the right
            if min(x, y, PW - 1 - x, PH - 1 - y) < 3:
                c = rgb555(240, 240, 240)
            elif (x // 8) % 2:
                c = rgb555(40 + 2 * y, 90 + x, 200 - 2 * y)
            else:
                c = rgb555(200 - x, 60 + 2 * y, 60)
            w = (z << 16) | c
            if (x - 60) ** 2 + (y - 30) ** 2 < 150:  # the hole
                w |= spec.PLATE_CLEAR
            words.append(w)
    return words


def main():
    cart = Cart("placed")
    img = cart.data(Table(image()), "plate")
    cv, cf = cube_mesh()
    box = Mesh(cv, cf)
    m_box = cart.data(box, "box")
    t, boot, nobj = cart.var("t"), cart.var("boot"), cart.var("n")

    p = cart.program()
    p.addi(t, 1)

    def send(q, off, n):
        q.push32(FAR_AT + off).store(spec.FAR_ADDR)
        q.set(spec.FAR_DMEM, int(img) + off)
        q.set(spec.FAR_LEN, n)
        q.set(spec.FAR_GO, spec.FAR_STORE)
    p.if_eq(boot, 0, lambda q: send(q, 0, 4096))
    p.if_eq(boot, 1, lambda q: send(q, 4096, PW * PH - 4096))
    go, done = p.label("go"), p.label("done")
    p.load(boot).push(2).emit("lt", f"jz {go}")
    p.addi(boot, 1)
    p.emit(f"jmp {done}")
    p.mark(go)

    B = spec.PLATE_BASE

    def plate(k, xy_ops, w, h, stride=0, at=FAR_AT):
        a = B + 1 + k * spec.PLATE_WORDS
        p.push32(at).store(a)
        xy_ops()
        p.store(a + 1)
        p.push32((h << 16) | w).store(a + 2)
        p.set(a + 3, stride)

    def xy(x_ops, y_ops):
        """push (y << 16) | (x & 0xFFFF)"""
        def f():
            p.emit(*y_ops).emit("shl 16")
            p.emit(*x_ops).push(0xFFFF).emit("and", "or")
        return f

    # A: x = -40 + (t*3 & 511), y = (t*2 & 255) - 20
    plate(0, xy([f"load {int(t)}", "push 3", "mul", "push 511", "and", "push 40", "sub"],
                [f"load {int(t)}", "push 2", "mul", "push 255", "and", "push 20", "sub"]),
          PW, PH)
    # B: off the top left
    plate(1, xy(["push -30"], ["push -25"]), PW, PH)
    # C: the left half by a stride, off the bottom right
    # (and 300 rows tall by its own account: the glass ends it, not its height)
    plate(2, xy(["push 290"], ["push 250"]), PW // 2, 300, stride=PW)
    # D: standing where A passes
    plate(3, xy(["push 150"], ["push 100"]), PW, PH)
    # a fifth, which a count of six must not reach, and would cover the middle
    plate(4, xy(["push 100"], ["push 120"]), PW, PH)
    p.set(B, 6)
    # ...and every eighth frame plate B is 1,120 wide: past PLATE_DIM, refused
    skip = p.label("w")
    p.load(t).push(7).emit("and", f"jz {skip}").emit(f"jmp {done}").mark(skip)
    p.push32((PH << 16) | (1024 + PW)).store(B + 1 + 1 * spec.PLATE_WORDS + 2)
    p.mark(done)

    p.set(spec.PICK_X, 190)
    p.set(spec.PICK_Y, 130)

    p.set(nobj, 0)
    # the swimmer: through the middle, nearer and farther, tumbling
    p.object(nobj, int(m_box),
             [f"load {int(t)}", "push 63", "and", "push 32", "sub", "push 3000", "mul"],
             int(-0.4 * ONE),
             [f"load {int(t)}", "push 127", "and", "push 2800", "mul", "push 140000", "add"],
             [f"load {int(t)}", "push 6", "mul", "push 1023", "and", "shl 10",
              f"load {int(t)}", "push 4", "mul", "push 1023", "and", "or"],
             box.flags | spec.OBJ_CULL | spec.OBJ_EDGE)
    # the pick's answers, as a place: x from PICK_Z, y from PICK_ID + 1
    p.object(nobj, int(m_box),
             [f"load {spec.PICK_Z}", "push 65535", "and", "push 3", "mul", "push 90000", "sub"],
             [f"load {spec.PICK_ID}", "push 1", "add", "push 30000", "mul", "push 60000", "add"],
             int(6 * ONE), 0, box.flags | spec.OBJ_CULL)
    p.load(nobj).store(spec.OL_BASE)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.boot(spec.FOG_RGB, 0x203040)
    cart.boot(spec.FOG_NEAR, 9000)
    cart.boot(spec.FOG_SHIFT, 11)
    cart.boot(spec.EDGE_RGB, 0xFFE040)
    cart.write(HERE / "placed.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
