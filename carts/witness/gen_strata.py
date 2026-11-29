#!/usr/bin/env python3
"""gen_strata.py -- writes carts/witness/strata.zol: spec.TEXB_PTR's witness.

A SLOT IS A WINDOW, MOVED AS THE PICTURE GOES DOWN THE GLASS. A wall
fills the screen and samples ONE slot; a box tumbles in front and samples
another. Between the bands of the picture the cart's list aims those
slots again, so the wall is a different page every 32 rows and the box
changes its page halfway down -- more pages on the glass than the
machine has slots to the eye, from two.

The band list, every frame (c counts 0..5, pages are far pages mod 6):

    band 1   slot 0 <- page c+1
    band 2   slot 0 <- page c+2
    band 3   nothing                (TEXB_NONE: a band passed by)
    band 4   slot 0 <- page c+4,  slot 1 <- page c     (two in a band)
    band 5   slot 0 <- page c+5
    band 6   slot 0 <- a page off the far end   (passed over)
    band 7   slot 0 <- page c+1
    band 8   slot 0 <- page c+3
    band 9   slot 0 <- page c       there is no band 9: never reached

Band 0 is TEXF_BASE's: slot 0 <- page c, slot 1 <- page c+3. Without it
the top of the next frame would begin with what band 8 left.

Three frames in six are something else: the list's first aim begins the
next band (band 1 has none); n is 200, read as TEXB_MAX; the pointer
names a list that does not fit, which is no list.

Run me after changing anything: python3 carts/witness/gen_strata.py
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
from zeta.forge import ONE, Cart, Mesh, TexturePage      # noqa: E402
from gen_aimed import IMAGES, N, STEP                    # noqa: E402
from gen_pages import uv_cube                            # noqa: E402

NEXT, NONE = spec.TEXB_NEXT, spec.TEXB_NONE


def wall():
    """off the glass on three sides, so the clipper cuts it, and a little
    over half of it wide: the whole glass textured is most of a frame"""
    h, l, r = 9 * ONE, -9 * ONE, ONE // 2
    verts = [l, -h, 0, r, -h, 0, r, h, 0, l, h, 0]
    uvs = [0 | (31 << 8), 31 | (31 << 8), 31, 0]
    return Mesh(verts, [(0, 2, 1, 0), (0, 3, 2, 0)], uvs=uvs)


def main():
    cart = Cart("strata")
    imgs = [cart.data(TexturePage(fn()), name) for name, fn in IMAGES]
    w, cube = wall(), uv_cube()
    m_wall, m_cube = cart.data(w, "wall"), cart.data(cube, "cube")
    t, boot, c, nobj = (cart.var("t"), cart.var("boot"), cart.var("c"),
                        cart.var("n"))
    blist = cart.var("blist", 1 + 200 + 1)

    p = cart.program()
    p.addi(t, 1)
    for k in range(N):
        def send(q, k=k):
            q.push32(k * STEP).store(spec.FAR_ADDR)
            q.set(spec.FAR_DMEM, int(imgs[k]))
            q.set(spec.FAR_LEN, spec.TEX_WORDS)
            q.set(spec.FAR_GO, spec.FAR_STORE)
        p.if_eq(boot, k, send)
    aim, done = p.label("aim"), p.label("done")
    p.load(boot).push(N).emit("lt", f"jz {aim}")
    p.addi(boot, 1)
    p.emit(f"jmp {done}")

    p.mark(aim)
    p.addi(c, 1)
    p.if_eq(c, N, lambda q: q.set(c, 0))

    def far_page(off):
        wrap, ok = p.label("wrap"), p.label("ok")
        p.load(c).push(off % N).emit("add", "dup").push(N).emit("lt", f"jz {wrap}")
        p.emit(f"jmp {ok}").mark(wrap).push(N).emit("sub").mark(ok)
        p.push(STEP).emit("mul")

    def entry(at, slot, off, bits=0):
        far_page(off)
        p.push32((slot << 24) | bits).emit("or").store(at)

    # band 0: TEXF_BASE
    entry(spec.TEXF_BASE + 1, 0, 0)
    entry(spec.TEXF_BASE + 2, 1, 3)
    p.set(spec.TEXF_BASE, 2)
    # bands 1..8, and one for a band that is not there
    rows = [(0, 1, 0), (0, 2, NEXT), None, (0, 4, NEXT), (1, 0, 0), (0, 5, NEXT),
            "off", (0, 1, NEXT), (0, 3, NEXT), (0, 0, NEXT)]
    k = 1
    for r in rows:
        if r is None:
            p.push32(NEXT | NONE | 77).store(int(blist) + k)
        elif r == "off":
            p.push32(NEXT | (spec.FAR_WORDS - spec.TEX_WORDS + 1)).store(int(blist) + k)
        else:
            entry(int(blist) + k, r[0], r[1], r[2])
        k += 1
    p.set(int(blist), k - 1)
    p.set(spec.TEXB_PTR, int(blist))

    # c == 2: the list's FIRST aim begins the next band -- band 1 has none,
    # and everything stands a band lower
    def lower(q):
        q.load(int(blist) + 1).push32(NEXT).emit("or").store(int(blist) + 1)
    p.if_eq(c, 2, lower)

    # c == 5: n is 200, read as TEXB_MAX. The aim for the band that is not
    # there is taken away, so band 8 runs on through the zeros (slot 0 <-
    # far address 0, a hundred and fifty times) to the 160th aim and
    # stops. The 200th aims slot 0 at page 5: a machine that read on
    # would paint band 8 from it.
    def long(q):
        q.set(int(blist) + k - 1, 0)
        q.push32((0 << 24) | (5 * STEP)).store(int(blist) + 200)
        q.set(int(blist), 200)
    p.if_eq(c, 5, long)

    # c == 3: the pointer names a list that does not fit below the top of
    # DMEM (it points into TEXF_BASE's own aims). No list: the whole glass
    # is band 0's pages.
    p.if_eq(c, 3, lambda q: q.set(spec.TEXB_PTR, spec.TEXF_BASE + 1))
    p.mark(done)

    p.set(nobj, 0)
    # (one level a row: a wall this size per pixel is a frame and a half)
    p.object(nobj, int(m_wall), 0, 0, int(8 * ONE), 0, w.flags | spec.OBJ_LODSPAN)
    p.object(nobj, int(m_cube), -ONE, 0, int(5 * ONE),
             [f"load {int(t)}", "push 5", "mul", "push 1023", "and", "shl 10",
              f"load {int(t)}", "push 3", "mul", "push 1023", "and", "or"],
             cube.flags | (1 << spec.OBJ_PAGE_SHIFT))
    p.load(nobj).store(spec.OL_BASE)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "strata.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
