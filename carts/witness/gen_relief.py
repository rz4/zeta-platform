#!/usr/bin/env python3
"""gen_relief.py -- writes carts/witness/relief.zol: PLATE_LIT's witness.

LIGHT A PIXEL. One image, 64 by 48, two words a pixel: a painted relief
of domes, each pixel's second word naming which way its surface faces --
one of 256 directions round the compass. The light table (spec.LIGHT_TAB)
says how bright each direction is, and the program TURNS the table a
notch every frame: a lamp goes round the painted domes, and no pixel of
the image is ever written again.

    A   whole, sliding across the glass and down it
    B   whole, hanging off the top left: columns left of the glass are
        two words each to step over
    C   its left half, by a stride, off the bottom right
    and one frame in eight there is no table: the plates are their own
    colours

A hole in the image is CLEAR, and a box swims through the plates' depths.

Run me after changing anything: python3 carts/witness/gen_relief.py
"""
import math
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

PW, PH = 64, 48
FAR_AT = 0x7FFC00                # crosses from bank 1 into bank 2


def rgb555(r, g, b):
    return ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)


def image():
    """two words a pixel: {z, clear, colour}, then the facing"""
    words = []
    for y in range(PH):
        for x in range(PW):
            cx, cy = (x % 16) - 7.5, (y % 16) - 7.5      # a dome every 16
            d = math.hypot(cx, cy)
            if d < 7:                                    # on a dome: facing outward
                face = int((math.atan2(cy, cx) / (2 * math.pi)) * 256) & 255
                c = rgb555(230, 200 - int(d * 8), 120)
            else:                                        # the flat between: facing up
                face = 192
                c = rgb555(90, 110, 160)
            z = 0x0300 + x * 0x0380
            w = (z << 16) | c
            if (x - 40) ** 2 + (y - 24) ** 2 < 40:
                w |= spec.PLATE_CLEAR
            words += [w, 0x5A5A00 | face]                # (the rest of it is not read)
    return words


def lamp():
    """the table, lamp at direction 0: bright facing it, dim facing away"""
    lev = [max(3, min(40, int(6 + 30 * max(0.0, math.cos(2 * math.pi * i / 256)))))
           for i in range(256)]
    return [lev[4 * k] | (lev[4 * k + 1] << 8) | (lev[4 * k + 2] << 16)
            | (lev[4 * k + 3] << 24) for k in range(64)]


def main():
    cart = Cart("relief")
    img = cart.data(Table(image()), "relief")
    base = cart.data(Table(lamp()), "lamp")
    cv, cf = cube_mesh()
    box = Mesh(cv, cf)
    m_box = cart.data(box, "box")
    t, boot, nobj, k = cart.var("t"), cart.var("boot"), cart.var("n"), cart.var("k")
    tab = cart.var("tab", spec.LIGHT_TAB_WORDS)

    p = cart.program()
    p.addi(t, 1)

    def send(q, off, n):
        q.push32(FAR_AT + off).store(spec.FAR_ADDR)
        q.set(spec.FAR_DMEM, int(img) + off)
        q.set(spec.FAR_LEN, n)
        q.set(spec.FAR_GO, spec.FAR_STORE)
    p.if_eq(boot, 0, lambda q: send(q, 0, 4096))
    p.if_eq(boot, 1, lambda q: send(q, 4096, 2 * PW * PH - 4096))
    go, done = p.label("go"), p.label("done")
    p.load(boot).push(2).emit("lt", f"jz {go}")
    p.addi(boot, 1)
    p.emit(f"jmp {done}")
    p.mark(go)

    # the lamp goes round: tab[k] = base[(k + t) & 63]
    loop = p.label("turn")
    p.set(k, 0)
    p.mark(loop)
    p.load(k).load(t).emit("add").push(63).emit("and").push(int(base)).emit("add", "loadi")
    p.load(k).push(int(tab)).emit("add", "storei")
    p.addi(k, 1)
    p.load(k).push(64).emit("lt", f"jz {loop}_x").emit(f"jmp {loop}").mark(f"{loop}_x")
    p.set(spec.LIGHT_TAB, int(tab))
    p.if_eq(t, 0, lambda q: None)
    off = p.label("dark")
    p.load(t).push(7).emit("and", f"jz {off}").emit(f"jmp {off}_x").mark(off)
    p.set(spec.LIGHT_TAB, 0)                    # one frame in eight: no table
    p.mark(f"{off}_x")

    B = spec.PLATE_BASE
    LIT = spec.PLATE_LIT

    def plate(i, x_ops, y_ops, w, h, stride=0):
        a = B + 1 + i * spec.PLATE_WORDS
        p.push32(FAR_AT).store(a)
        p.emit(*y_ops).emit("shl 16")
        p.emit(*x_ops).push(0xFFFF).emit("and", "or").store(a + 1)
        p.push32((h << 16) | w).store(a + 2)
        p.push32(LIT | stride).store(a + 3)

    plate(0, [f"load {int(t)}", "push 3", "mul", "push 511", "and", "push 40", "sub"],
          [f"load {int(t)}", "push 2", "mul", "push 255", "and", "push 20", "sub"], PW, PH)
    plate(1, ["push -21"], ["push -17"], PW, PH)
    plate(2, ["push 300"], ["push 262"], PW // 2, PH, stride=2 * PW)
    plate(3, ["push 130"], ["push 110"], PW, PH)
    p.set(B, 4)
    p.mark(done)

    p.set(nobj, 0)
    p.object(nobj, int(m_box),
             [f"load {int(t)}", "push 63", "and", "push 32", "sub", "push 3000", "mul"],
             int(-0.4 * ONE),
             [f"load {int(t)}", "push 127", "and", "push 2800", "mul", "push 140000", "add"],
             [f"load {int(t)}", "push 6", "mul", "push 1023", "and", "shl 10",
              f"load {int(t)}", "push 4", "mul", "push 1023", "and", "or"],
             box.flags | spec.OBJ_CULL)
    p.load(nobj).store(spec.OL_BASE)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "relief.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
