#!/usr/bin/env python3
"""gen_paged.py -- writes carts/witness/paged.zol: the witness of spec.PAGE_TAG, spec.OBJ_FIGURE and spec.OBJ_PART.

PAGED MESHES AND A FIGURE. Four pages and three part records go out to the far memory in the first two frames; after that
nothing is moved, and every frame draws

    A   a run of two pages as ONE outlined object, tumbling, swimming from far off THROUGH THE NEAR PLANE and back -- its
        faces are cut by the clipper, and the outline runs round both pages as one
    B   a run of three pages whose middle one is REFUSED (no corners): the first and the third are drawn
    C   a FIGURE: a body that draws nothing, turning in yaw, leaning in pitch and banking in roll, and its three parts out
        of the far memory, each with a turn and a place of its own. Their pixels are the body's: one outline round the figure
    D   an ordinary box, listed AFTER the figure: it is still the list's place 3, because parts take none
    E   a second small box that stands where the PICK's answers put it (the pick watches a pixel the figure crosses)
    F   THE GROUND: one page of large faces, forty units across, WITH NO TURN AT ALL, under everything. An object that is not
        turned takes the short way to the camera's turn; a chip that got that way wrong (frontier 57's first fitted source,
        2026-12-30: the camera's yaw applied in the wrong pair of axes) drew every tumbling thing right and lost the ground.
        The camera turns and nods a little every frame so that the ground's path is exercised.

Not here, on purpose: a lit part (the law says its heading is its own and its body's; the silicon does not do that yet).

Run me after changing anything: python3 carts/witness/gen_paged.py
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

SLOT = 40                        # the four pages: far slots 40..43
RECS = 45 * spec.PAGE_WORDS      # the part records, straight after the fifth page (the ground, slot 44)


def page(mesh=None):
    """a mesh as a page: its header, then its own words without the two counts"""
    if mesh is None:
        return [0] * spec.PAGE_WORDS                     # no corners: refused
    w = mesh.words()
    out = [w[0] | w[1] << 9 | 511 << 18] + w[2:]
    assert len(out) <= spec.PAGE_WORDS
    return out + [0] * (spec.PAGE_WORDS - len(out))


def slab(sx, sy, sz, tint):
    """the cube, stretched and re-tinted"""
    cv, cf = cube_mesh()
    v = [int(c * s) for k, c in enumerate(cv) for s in [(sx, sy, sz)[k % 3]]]
    return Mesh(v, [(a, b, c, (rgb >> 1 & 0x7F7F7F) + tint) for a, b, c, rgb in cf])


def ground():
    """a chequer of four big squares, forty units across, lying at y = 0 of its own frame"""
    S = 20 * ONE
    v = [x * S for p_ in ((-1, 0, -1), (0, 0, -1), (1, 0, -1), (-1, 0, 0), (0, 0, 0), (1, 0, 0), (-1, 0, 1), (0, 0, 1), (1, 0, 1)) for x in p_]
    f = []
    for qx in (0, 1):
        for qz in (0, 1):
            a = qz * 3 + qx; rgb = 0x565046 if (qx + qz) & 1 else 0x8A8474
            f += [(a, a + 3, a + 4, rgb), (a, a + 4, a + 1, rgb), (a, a + 4, a + 3, rgb), (a, a + 1, a + 4, rgb)]   # (both ways round: seen from above whatever the winding)
    return Mesh(v, f)


def run(slot, count):
    return spec.PAGE_TAG << 24 | count << 16 | slot


def main():
    cart = Cart("paged")
    cv, cf = cube_mesh()
    box = Mesh(cv, cf)
    m_box = cart.data(box, "box")
    pages = cart.data(Table(page(box) + page(slab(0.5, 1.6, 0.5, 0x004060)) + page() + page(slab(1.4, 0.3, 0.9, 0x305010))), "pages")
    PART = spec.OBJ_PART | spec.OBJ_CULL | spec.OBJ_EDGE
    tail = cart.data(Table(page(ground()) + [run(SLOT, 1), int(0.9 * ONE), 0, 0, 100, PART,
                            run(SLOT + 1, 1), int(-0.9 * ONE), int(0.2 * ONE), 0, 60 << 10, PART,
                            run(SLOT + 3, 1), 0, int(1.1 * ONE), int(0.3 * ONE), 200 | 40 << 20, PART]), "ground_and_parts")
    fig = cart.data(Table([3, RECS]), "figure")
    t, boot, nobj = cart.var("t"), cart.var("boot"), cart.var("n")

    p = cart.program()
    p.addi(t, 1)

    def send(q, far, src, n):
        q.push32(far).store(spec.FAR_ADDR)
        q.set(spec.FAR_DMEM, src)
        q.set(spec.FAR_LEN, n)
        q.set(spec.FAR_GO, spec.FAR_STORE)
    p.if_eq(boot, 0, lambda q: send(q, SLOT * spec.PAGE_WORDS, int(pages), 4 * spec.PAGE_WORDS))
    p.if_eq(boot, 1, lambda q: send(q, (SLOT + 4) * spec.PAGE_WORDS, int(tail), spec.PAGE_WORDS + 18))
    go, done = p.label("go"), p.label("done")
    p.load(boot).push(2).emit("lt", f"jz {go}")
    p.addi(boot, 1)
    p.set(spec.OL_BASE, 0)
    p.emit(f"jmp {done}")
    p.mark(go)

    p.set(spec.PICK_X, 215)
    p.set(spec.PICK_Y, 150)
    p.set(nobj, 0)
    T = f"load {int(t)}"
    # A: two pages, one outlined object, through the near plane (z from 6.5 down to 0.4 and back)
    p.object(nobj, lambda q: q.push32(run(SLOT, 2)),
             int(-0.35 * ONE), int(-0.6 * ONE),
             [T, "push 127", "and", "push 64", "sub", "dup", "mul", "push 100", "mul", "push 26000", "add"],
             [T, "push 5", "mul", "push 1023", "and", "shl 10", T, "push 3", "mul", "push 1023", "and", "or"],
             spec.OBJ_CULL | spec.OBJ_EDGE)
    # B: three pages, the middle one refused
    p.object(nobj, lambda q: q.push32(run(SLOT + 1, 3)), int(-2.6 * ONE), int(0.6 * ONE), int(7 * ONE),
             [T, "push 4", "mul", "push 1023", "and"], spec.OBJ_CULL)
    # C: the figure -- heading, lean and bank all moving; nothing of its own
    p.object(nobj, int(fig),
             [T, "push 63", "and", "push 32", "sub", "push 900", "mul", "push 80000", "add"],
             int(-0.5 * ONE), int(5 * ONE),
             [T, "push 6", "mul", "push 1023", "and",
              T, "push 2", "mul", "push 127", "and", "push 64", "sub", "push 1023", "and", "shl 10", "or",
              T, "push 3", "mul", "push 63", "and", "push 32", "sub", "push 1023", "and", "shl 20", "or"],
             spec.OBJ_FIGURE | spec.OBJ_EDGE)
    # D: an ordinary box, after the figure
    p.object(nobj, int(m_box), int(2.7 * ONE), int(0.9 * ONE), int(7 * ONE),
             [T, "push 7", "mul", "push 1023", "and"], box.flags | spec.OBJ_EDGE)
    # E: the pick's answers, as a place
    p.object(nobj, int(m_box),
             [f"load {spec.PICK_Z}", "push 65535", "and", "push 3", "mul", "push 150000", "sub"],
             [f"load {spec.PICK_ID}", "push 1", "add", "push 4000", "mul", "push 150000", "sub"],
             int(8 * ONE), 0, box.flags)
    # F: the ground, unturned
    p.object(nobj, lambda q: q.push32(run(SLOT + 4, 1)), 0, int(-1.4 * ONE), int(6 * ONE), 0, spec.OBJ_CULL)
    p.load(nobj).store(spec.OL_BASE)
    # the camera: a slow yaw to and fro and a nod, so the unturned ground meets a turned view
    p.emit(T, "push 3", "mul", "push 127", "and", "push 64", "sub", "push 1023", "and").store(spec.CAM_YAW)
    p.emit(T, "push 31", "and", "push 12", "add").store(spec.CAM_PITCH)
    p.mark(done)
    p.emit("halt")

    cart.boot(spec.CAM_Z, 0)
    cart.boot(spec.EDGE_RGB, 0xFFE040)
    cart.write(HERE / "paged.zol")
    print(cart.report())


if __name__ == "__main__":
    main()
