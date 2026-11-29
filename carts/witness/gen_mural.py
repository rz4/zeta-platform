#!/usr/bin/env python3
"""gen_mural.py -- writes carts/witness/mural.zol: spec.OBJ_JOIN's witness.

PAGES JOINED. One picture 128 texels square, cut into sixteen pages. In
its first sixteen frames the cart sends them to the far memory; on the
seventeenth it lists sixteen aims (spec.TEXF_BASE) and the slots fill in
one frame; after that nothing loads. Three things wear it:

    the MURAL    two faces, coordinates 0..127, page 0: all sixteen slots
                 read as one texture. It swings across the screen's edges,
                 so joined faces go through the clipper.
    the BOX      tumbling, coordinates 0..63, page 0: the 64 square that
                 is slots 0, 1, 4 and 5 -- the picture's first quarter
    the STRAY    a small panel, coordinates 0..127, page 12: its slots run
                 12, 13, 14, 15 and then PAST THE LAST. Those read as page
                 0, by the rule every page out of range obeys.
    a PLAIN one  not joined, page 3, drawn after the others

Run me after changing anything: python3 carts/witness/gen_mural.py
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
from zeta.forge import ONE, Cart, Mesh, TexturePage      # noqa: E402

N = 16                           # pages: four rows of four
STEP = 0x0FF000                  # far words between them: every bank reached


def rgb555(r, g, b):
    return ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)


def picture():
    """128 x 128: rings about the middle, a sun, a frame, and a thin grid
    that does NOT fall on the page seams -- a join that slipped a texel
    would break a ring."""
    px = [[0] * 128 for _ in range(128)]
    for y in range(128):
        for x in range(128):
            d = math.hypot(x - 63.5, y - 63.5)
            ring = int(d / 7) % 2
            r = 40 + 2 * y if ring else 220 - y
            g = 60 + x if ring else 200 - x
            b = 200 - int(d * 2) if ring else 40 + int(d * 2)
            if math.hypot(x - 96, y - 30) < 13:
                r, g, b = 250, 220, 40
            if x % 19 == 9 or y % 23 == 11:
                r, g, b = 16, 16, 24
            if min(x, y, 127 - x, 127 - y) < 3:
                r, g, b = 240, 240, 240
            px[y][x] = rgb555(max(0, min(255, r)), max(0, min(255, g)),
                              max(0, min(255, b)))
    return px


def quad(size, top):
    """a panel in the xy plane facing -z, coordinates 0..top"""
    h = int(size * ONE)
    verts = [-h, -h, 0, h, -h, 0, h, h, 0, -h, h, 0]
    uvs = [0 | (top << 8), top | (top << 8), top, 0]
    return Mesh(verts, [(0, 2, 1, 0), (0, 3, 2, 0)], uvs=uvs)


def box(top):
    verts, uvs, faces = [], [], []
    dirs = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
            ((0, 1, 0), (0, 0, 1), (1, 0, 0)), ((0, -1, 0), (0, 0, -1), (1, 0, 0)),
            ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]
    for n, u, v in dirs:
        b = len(verts) // 3
        for su, sv in ((0, 0), (1, 0), (1, 1), (0, 1)):
            pu, pv = su * 2 - 1, sv * 2 - 1
            verts += [int((n[k] + u[k] * pu + v[k] * pv) * ONE) for k in range(3)]
            uvs.append((su * top) | ((sv * top) << 8))
        faces += [(b, b + 1, b + 2, 0), (b, b + 2, b + 3, 0)]
    return Mesh(verts, faces, uvs=uvs)


def main():
    cart = Cart("mural")
    pic = picture()
    imgs = [cart.data(TexturePage([row[32 * i:32 * i + 32]
                                   for row in pic[32 * j:32 * j + 32]]), f"p{j}{i}")
            for j in range(4) for i in range(4)]
    mural, small, cube = quad(3.0, 127), quad(1.0, 127), box(63)
    plain = quad(0.7, 31)
    m_plain = cart.data(plain, "plain")
    m_mural, m_small, m_cube = (cart.data(mural, "mural"), cart.data(small, "stray"),
                                cart.data(cube, "box"))
    t, boot, nobj = cart.var("t"), cart.var("boot"), cart.var("n")

    p = cart.program()
    p.addi(t, 1)
    for k in range(N):
        def send(q, k=k):
            q.push32(k * STEP + 100).store(spec.FAR_ADDR)
            q.set(spec.FAR_DMEM, int(imgs[k]))
            q.set(spec.FAR_LEN, spec.TEX_WORDS)
            q.set(spec.FAR_GO, spec.FAR_STORE)
        p.if_eq(boot, k, send)

    def aim(q):
        for k in range(N):
            q.push32((k << 24) | (k * STEP + 100)).store(spec.TEXF_BASE + 1 + k)
        q.set(spec.TEXF_BASE, N)
    p.set(spec.TEXF_BASE, 0)
    p.if_eq(boot, N, aim)
    go = p.label("go")
    p.load(boot).push(N + 1).emit("lt", f"jz {go}")
    p.addi(boot, 1)
    p.mark(go)

    J = spec.OBJ_JOIN
    p.set(nobj, 0)
    # the mural: swinging, and sliding out past the right edge and back
    p.object(nobj, int(m_mural),
             [f"load {int(t)}", "push 63", "and", "push 4096", "mul"], 0, int(6.5 * ONE),
             [f"load {int(t)}", "push 2", "mul", "push 127", "and", "push 64", "sub",
              "push 1023", "and"],
             mural.flags | J)
    p.object(nobj, int(m_cube), int(-2.6 * ONE), int(-1.4 * ONE), int(5 * ONE),
             [f"load {int(t)}", "push 5", "mul", "push 1023", "and", "shl 10",
              f"load {int(t)}", "push 3", "mul", "push 1023", "and", "or"],
             cube.flags | spec.OBJ_CULL | J)
    p.object(nobj, int(m_small), int(-2.8 * ONE), int(1.6 * ONE), int(5 * ONE), 0,
             small.flags | J | (12 << spec.OBJ_PAGE_SHIFT))
    # ...and a panel that is NOT joined, drawn last, on page 3: after all
    # that, a plain page is still the object's own
    p.object(nobj, int(m_plain), int(-0.9 * ONE), int(1.9 * ONE), int(5 * ONE), 0,
             plain.flags | (3 << spec.OBJ_PAGE_SHIFT))
    p.load(nobj).store(spec.OL_BASE)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.write(HERE / "mural.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
