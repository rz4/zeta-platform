"""test_where.py -- spec.PERC_BASE: each object's box and its count in the window.

The box and the window count are read off the identity plane, as VIS is;
so, as test_visible.py does, they are held against something that never
touches that plane: draw the frame WITHOUT the object and see which
pixels moved.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zeta import cabinet, carts, gpu, spec

ONE = 65536
WIN = 40 | 120 << 8 | 36 << 16 | 108 << 24


def _scene():
    """Three cubes apart on a floor no cube's colour is in (test_visible's)."""
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("seen")))
    m.frame(0)
    b = spec.OL_BASE + 1
    ground, cube = m.vm.dmem[b], m.vm.dmem[b + spec.OL_STRIDE]
    d = list(m.vm.dmem)
    places = [(-2.2, 4.0), (0.0, 4.0), (2.2, 4.0)]
    d[spec.OL_BASE] = 1 + len(places)
    rec = [(ground, 0, 0, 0)] + [(cube, round(x * ONE), 0, round(z * ONE))
                                 for x, z in places]
    for k, (mesh, x, y, z) in enumerate(rec):
        e = spec.OL_BASE + 1 + k * spec.OL_STRIDE
        d[e:e + 6] = [mesh, x & spec.WORD_MASK, y, z, 0, spec.OBJ_CULL]
    d[spec.FOV_WIN] = WIN
    return m, d


def _render(m, d):
    d = list(d)
    return np.asarray(gpu.render(d, m._cram, m._tex)), d


def test_a_box_is_where_the_object_leaves_from():
    m, d = _scene()
    here, out = _render(m, d)
    for k in range(4):
        gone_d = list(d)
        gone_d[spec.OL_BASE + 1 + k * spec.OL_STRIDE] = 0
        gone, _ = _render(m, gone_d)
        ys, xs = np.nonzero((gone != here).any(axis=2))
        want = (int(xs.min()) >> 1 | (int(xs.max()) >> 1) << 8
                | (int(ys.min()) >> 1) << 16 | (int(ys.max()) >> 1) << 24)
        assert out[spec.PERC_BASE + 2 * k] == want, (
            f"object {k}: box {out[spec.PERC_BASE + 2 * k]:#x}, "
            f"the pixels that left with it span {want:#x}")
        inside = ((xs >> 1 >= 40) & (xs >> 1 < 120)
                  & (ys >> 1 >= 36) & (ys >> 1 < 108))
        assert out[spec.PERC_BASE + 2 * k + 1] == int(inside.sum())


def test_an_object_the_glass_did_not_show_has_its_min_above_its_max():
    m, d = _scene()
    _, out = _render(m, d)
    for k in (4, 63, 64, 300, spec.OLX_MAX - 1):       # not in the list at all
        assert out[spec.PERC_BASE + 2 * k] == spec.PERC_UNSEEN
        assert out[spec.PERC_BASE + 2 * k + 1] == 0
    e = spec.OL_BASE + 1 + 2 * spec.OL_STRIDE          # ...and one behind the lens
    d[e + 3] = (-50 * ONE) & spec.WORD_MASK
    _, out = _render(m, d)
    assert out[spec.PERC_BASE + 4] == spec.PERC_UNSEEN


def test_the_window_count_never_passes_the_whole_count():
    m, d = _scene()
    _, out = _render(m, d)
    for k in range(4):
        assert out[spec.PERC_BASE + 2 * k + 1] <= out[spec.VIS_BASE + k]
    d[spec.FOV_WIN] = 0 | 160 << 8 | 0 << 16 | 144 << 24     # the whole glass
    _, out = _render(m, d)
    for k in range(4):
        assert out[spec.PERC_BASE + 2 * k + 1] == out[spec.VIS_BASE + k]


def test_nothing_is_written_until_a_window_is_named():
    m, d = _scene()
    d[spec.FOV_WIN] = 0
    for i in range(2 * spec.OLX_MAX):
        d[spec.PERC_BASE + i] = 0xBEE000 + i
    _, out = _render(m, d)
    assert all(out[spec.PERC_BASE + i] == 0xBEE000 + i
               for i in range(2 * spec.OLX_MAX))


def test_it_changes_no_picture():
    m, d = _scene()
    with_, _ = _render(m, d)
    d[spec.FOV_WIN] = 0
    without, _ = _render(m, d)
    assert (with_ == without).all()


def test_no_cart_in_the_tree_already_lives_in_these_cells():
    lo, hi = spec.PERC_BASE, spec.PERC_BASE + 2 * spec.OLX_MAX
    for name in carts.names():
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        if name != "where":
            assert m.vm.dmem[spec.FOV_WIN] == 0, f"{name} boots a window"
        assert not any(m.vm.dmem[lo:hi]), f"{name} boots data into the boxes"
