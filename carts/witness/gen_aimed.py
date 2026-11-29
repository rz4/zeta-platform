#!/usr/bin/env python3
"""gen_aimed.py -- writes carts/witness/aimed.zol: spec.TEXF_BASE's witness.

PAGES OUT OF THE FAR MEMORY, AS MANY A FRAME AS THE CART LISTS. The
loader moved one page a frame, out of DMEM. This cart sends six pages to
the far memory in its first six frames -- a bank and many rows apart --
and from then on never loads a page through TEX_SRC again. Every frame
it writes a list of AIMS, and every frame the four cubes wear different
pages: four loads a frame where there was one, from memory the program
cannot see.

The list, each frame (c counts 0..5 and round again):

    aims 0..3   slots 0..3  <-  far pages c, c+1, c+2, c+3 (mod 6)
    aim 4       slot 1      <-  a page one word off the END of the far
                                memory: passed over, slot 1 keeps aim 1's
    aim 5       slot 21     <-  far page c+4: a slot that does not exist
                                reads as slot 0 (spec.tex_page), and it
                                comes AFTER aim 0 -- so cube 0 wears page
                                c+4, not page c. Order, and the rule.
    aims 6..19  zeros       :   slot 0 <- far address 0

n is 6, and one frame in six it is 25: read as TEXF_MAX, so aims 6..19
load too and cube 0 wears page 0. The word just past the list (where a
21st aim would be) aims slot 2 at page 5; a machine that did not stop at
TEXF_MAX would put it on cube 2.

The outer cubes stand across the screen's edges: textured faces through
the clipper, wearing far pages.

Run me after changing anything: python3 carts/witness/gen_aimed.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "zeta" / "spec.py").is_file())
sys.path.insert(0, str(ROOT))
from zeta import carts as _carts                         # noqa: E402
_carts.on_path()                 # sibling generators, wherever they live

from zeta import spec                                    # noqa: E402
from zeta.forge import ONE, Cart, TexturePage            # noqa: E402
from gen_pages import PAGES, rgb555, uv_cube             # noqa: E402

STEP = 0x2AAAA0                  # far words between pages: 5 * STEP is in
N = 6                            # the last bank, and no page starts a row


def stripes():
    A, B = rgb555(0x20, 0x40, 0xD0), rgb555(0xF0, 0xE0, 0x30)
    return [[A if (x + y) % 8 < 4 else B for x in range(32)] for y in range(32)]


def dots():
    A, B = rgb555(0x90, 0x18, 0xA0), rgb555(0x30, 0xE0, 0x50)
    return [[B if (x % 8 - 4) ** 2 + (y % 8 - 4) ** 2 < 6 else A
             for x in range(32)] for y in range(32)]


IMAGES = PAGES + [("stripes", stripes), ("dots", dots)]


def main():
    cart = Cart("aimed")
    imgs = [cart.data(TexturePage(fn()), name) for name, fn in IMAGES]
    mesh = cart.data(uv_cube(), "cube")

    yaw, pit = cart.var("yaw"), cart.var("pitch")
    nobj, boot, c = cart.var("n"), cart.var("boot"), cart.var("c")

    p = cart.program()
    p.addi(yaw, 5).load(yaw).push(1023).emit("and").store(yaw)
    p.addi(pit, 3).load(pit).push(1023).emit("and").store(pit)

    # ---- six frames: a page a frame, DMEM -> the far memory -----------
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

    # ---- every frame after: the aims ----------------------------------
    p.mark(aim)
    p.addi(c, 1)
    p.if_eq(c, N, lambda q: q.set(c, 0))

    def far_page(off):
        """push the far address of page (c + off) mod 6"""
        wrap, ok = p.label("wrap"), p.label("ok")
        p.load(c).push(off).emit("add", "dup").push(N).emit("lt", f"jz {wrap}")
        p.emit(f"jmp {ok}").mark(wrap).push(N).emit("sub").mark(ok)
        p.push(STEP).emit("mul")

    for k in range(4):
        far_page(k)
        p.push32(k << 24).emit("or").store(spec.TEXF_BASE + 1 + k)
    p.push32((1 << 24) | (spec.FAR_WORDS - spec.TEX_WORDS + 1))
    p.store(spec.TEXF_BASE + 5)
    far_page(4)
    p.push32(21 << 24).emit("or").store(spec.TEXF_BASE + 6)
    p.push32((2 << 24) | (5 * STEP)).store(spec.TEXF_BASE + 1 + spec.TEXF_MAX)
    p.set(spec.TEXF_BASE, 6)
    p.if_eq(c, 5, lambda q: q.set(spec.TEXF_BASE, spec.TEXF_MAX + 5))
    p.mark(done)

    # ---- four cubes, a slot each, the outer two across the edges ------
    p.set(nobj, 0)
    for k in range(4):
        x = (k - 1.5) * 3.3
        p.object(nobj, int(mesh),
                 int(x * ONE), 0, int(7.5 * ONE),
                 [f"load {int(pit)}", "shl 10", f"load {int(yaw)}", "or"],
                 uv_cube().flags | (k << spec.OBJ_PAGE_SHIFT))
    p.load(nobj).store(spec.OL_BASE)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "aimed.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
