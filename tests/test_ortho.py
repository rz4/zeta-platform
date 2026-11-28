"""test_ortho.py -- spec.CAM_ORTHO: one depth divides every vertex."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zeta import cabinet, carts, gpu, spec

ONE = 65536


def _scene():
    """seen.zol's meshes, three cubes at three depths, nothing else."""
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("seen")))
    m.frame(0)
    b = spec.OL_BASE + 1
    cube = m.vm.dmem[b + spec.OL_STRIDE]
    d = list(m.vm.dmem)
    places = [(-2.5, 2.0), (0.0, 6.0), (2.5, 12.0)]
    d[spec.OL_BASE] = len(places)
    for k, (x, z) in enumerate(places):
        e = spec.OL_BASE + 1 + k * spec.OL_STRIDE
        d[e:e + 6] = [cube, round(x * ONE) & spec.WORD_MASK, 0,
                      round(z * ONE), 0, spec.OBJ_CULL]
    return m, d


def _render(m, d):
    d = list(d)
    return np.asarray(gpu.render(d, m._cram, m._tex)), d


def test_nothing_shrinks_with_distance():
    m, d = _scene()
    d[spec.CAM_ORTHO] = 8 * ONE
    _, out = _render(m, d)
    seen = [out[spec.VIS_BASE + k] for k in range(3)]
    assert min(seen) > 500
    assert max(seen) - min(seen) <= max(seen) // 50, (
        f"three equal cubes at depths 2, 6 and 12 show {seen} pixels")
    d[spec.CAM_ORTHO] = 0
    _, out = _render(m, d)
    persp = [out[spec.VIS_BASE + k] for k in range(3)]
    assert persp[0] > 4 * persp[2], f"the perspective camera: {persp}"


def test_the_cell_is_off_unless_it_holds_a_depth_the_divider_can_take():
    m, d = _scene()
    base, _ = _render(m, d)
    for v in (0, 1, spec.ZNEAR - 1, 0x80000000, 0xFFFFFFFF):
        d[spec.CAM_ORTHO] = v
        assert spec.ortho_depth(d) == 0
        fb, _ = _render(m, d)
        assert (fb == base).all(), f"CAM_ORTHO = {v:#x} moved the picture"
    d[spec.CAM_ORTHO] = spec.ZNEAR
    assert spec.ortho_depth(d) == spec.ZNEAR


def test_a_pixel_keeps_the_depth_it_really_has():
    """Projected at one depth, STORED at its own: the gaze reads three
    different depths off three cubes the same size."""
    m, d = _scene()
    d[spec.CAM_ORTHO] = 8 * ONE
    empty = list(d)
    empty[spec.OL_BASE] = 0
    bare, _ = _render(m, empty)
    where = []
    for k in range(3):                      # each cube alone: where is it?
        one = list(d)
        for j in range(3):
            if j != k:
                one[spec.OL_BASE + 1 + j * spec.OL_STRIDE] = 0
        fb, _ = _render(m, one)
        ys, xs = np.nonzero((fb != bare).any(axis=2))
        where.append((int(np.median(xs)), int(np.median(ys))))
    where.sort(key=lambda p: p[1] * spec.W + p[0])          # scan order
    d[spec.GAZE_BASE] = 3
    for i, (x, y) in enumerate(where):
        d[spec.GAZE_BASE + 1 + i] = (y << 16) | x
    _, out = _render(m, d)
    ans = [out[spec.GAZE_ANS + i] for i in range(3)]
    assert spec.GAZE_NONE not in ans and all(a >> 16 for a in ans), ans
    z = sorted(a & 0xFFFF for a in ans)
    assert z[0] < z[1] < z[2] and z[2] > 2 * z[0], z   # 6, 10 and 16 units off


def test_a_face_at_the_lens_is_not_drawn_and_not_clipped():
    m, d = _scene()
    e = spec.OL_BASE + 1
    d[spec.OL_BASE] = 1
    d[e + 1], d[e + 3] = 0, spec.s32(d[spec.CAM_Z]) & spec.WORD_MASK   # ON the lens
    d[spec.CAM_ORTHO] = 8 * ONE
    _render(m, d)
    assert gpu.LAST["ortho_dropped"] > 0
    # switching the clipper off changes nothing: it was never asked
    from zeta import clip
    with_, _ = _render(m, d)
    keep, clip.clip = clip.clip, lambda tri: []
    try:
        without, _ = _render(m, d)
    finally:
        clip.clip = keep
    assert (with_ == without).all()
    # ...where the perspective camera would have cut it and drawn the rest
    d[spec.CAM_ORTHO] = 0
    cut, _ = _render(m, d)
    assert gpu.LAST["ortho_dropped"] == 0


def test_no_cart_in_the_tree_already_lives_in_the_cell():
    for name in carts.names():
        if name == "ortho":
            continue
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        assert m.vm.dmem[spec.CAM_ORTHO] == 0, f"{name} boots data into CAM_ORTHO"
