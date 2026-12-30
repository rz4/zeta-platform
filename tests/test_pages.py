"""PAGED MESHES (spec.PAGE_TAG): the law.

A mesh read out of the far memory, a page at a time, is the SAME PICTURE, to the
pixel -- and the same owners, the same pick ids -- as those meshes sitting in the
data memory and listed one after another: only where the words are read from has
changed. And what the rule refuses draws nothing.
"""
import numpy as np
import pytest

from zeta import gpu, spec
from zeta.forge import ONE

MESH_AT = 400


def _mesh(seed, nv=40, nf=60, attr=False):
    r = np.random.default_rng(seed)
    v = r.integers(-90000, 90000, (nv, 3))
    faces = [tuple(int(i) for i in r.choice(nv, 3, replace=False)) for _ in range(nf)]
    rgb = [int(x) for x in r.integers(1, 1 << 24, nf)]
    cw = [int(x) for x in r.integers(1, 1 << 24, nv)] if attr else []
    return [int(x) & 0xFFFFFFFF for x in v.reshape(-1)] + cw + [w for (a, b, c), col in zip(faces, rgb) for w in (a | b << 10 | c << 20, col)], nv, nf


def _far(pages):
    """pages: {slot: (payload, nv, nf)} -> the reader gpu.render takes"""
    mem = {}
    for slot, (pay, nv, nf) in pages.items():
        for i, w in enumerate([nv | nf << 9 | 511 << 18] + pay):
            mem[slot * spec.PAGE_WORDS + i] = w
    return lambda addrs: np.array([mem.get(int(a), 0) for a in np.asarray(addrs).ravel()], np.int64).reshape(np.asarray(addrs).shape)


def _dmem(records, cam=(0, 0, 0, 0, 0)):
    d = [0] * spec.DMEM_WORDS
    for c, v in zip((spec.CAM_X, spec.CAM_Y, spec.CAM_Z), cam[:3]):
        d[c] = int(v * ONE) & 0xFFFFFFFF
    d[spec.CAM_YAW], d[spec.CAM_PITCH] = cam[3], cam[4]
    d[spec.OL_BASE] = len(records)
    for k, r in enumerate(records):
        d[spec.OL_BASE + 1 + k * spec.OL_STRIDE:spec.OL_BASE + 1 + (k + 1) * spec.OL_STRIDE] = [int(x) & 0xFFFFFFFF for x in r]
    return d


def _place(at, ang, flags):
    return [int(at[0] * ONE), int(at[1] * ONE), int(at[2] * ONE), ang, flags]


@pytest.mark.parametrize("flags", [0, spec.OBJ_CULL, spec.OBJ_GOURAUD, spec.OBJ_GOURAUD | spec.OBJ_CULL])
@pytest.mark.parametrize("pose", [((0, 0, 5), 0), ((0.6, -0.3, 4), 100 | 37 << 10 | 900 << 20), ((0, 0, 1.2), 300)])
def test_a_page_is_the_mesh_it_holds(flags, pose):
    at, ang = pose
    attr = bool(flags & spec.OBJ_GOURAUD)
    pay, nv, nf = _mesh(1, attr=attr)
    # in the data memory
    d = _dmem([[MESH_AT] + _place(at, ang, flags)])
    d[MESH_AT:MESH_AT + 2 + len(pay)] = [nv, nf] + pay
    a = gpu.render(d, far=_far({}))
    assert (a != a[0, 0]).any(), "the mesh must reach the glass or the test proves nothing"
    # as a page
    d2 = _dmem([[spec.PAGE_TAG << 24 | 1 << 16 | 7] + _place(at, ang, flags)])
    b = gpu.render(d2, far=_far({7: (pay, nv, nf)}))
    assert np.array_equal(a, b)
    assert [d[c] for c in (spec.PICK_ID, spec.PICK_Z)] == [d2[c] for c in (spec.PICK_ID, spec.PICK_Z)]


def test_a_run_of_pages_is_one_object_and_its_faces_are_numbered_through():
    m1, m2 = _mesh(2), _mesh(3)
    at, ang, flags = (0.2, 0.1, 4), 50, spec.OBJ_EDGE
    d = _dmem([[spec.PAGE_TAG << 24 | 2 << 16 | 20] + _place(at, ang, flags)])
    a = gpu.render(d, far=_far({20: m1, 21: m2}))
    assert gpu.LAST["page_n"] == 2
    # the same two meshes in the data memory, as two objects: the same pixels where
    # neither is an edge of the other (one object's outline does not run between its pages)
    d2 = _dmem([[MESH_AT] + _place(at, ang, 0), [MESH_AT + 2000] + _place(at, ang, 0)])
    d2[MESH_AT:MESH_AT + 2 + len(m1[0])] = [m1[1], m1[2]] + m1[0]
    d2[MESH_AT + 2000:MESH_AT + 2002 + len(m2[0])] = [m2[1], m2[2]] + m2[0]
    b = gpu.render(d2, far=_far({}))
    d3 = _dmem([[spec.PAGE_TAG << 24 | 2 << 16 | 20] + _place(at, ang, 0)])
    c = gpu.render(d3, far=_far({20: m1, 21: m2}))
    assert np.array_equal(b, c)
    assert d3[spec.VIS_BASE] == d2[spec.VIS_BASE] + d2[spec.VIS_BASE + 1] > 0           # one owner for both pages (VIS is by list place)
    assert (a != c).any()                                                              # and one outline round them


@pytest.mark.parametrize("word", [spec.PAGE_TAG << 24 | 0 << 16 | 7,            # no pages
                                  spec.PAGE_TAG << 24 | 1 << 23 | 1 << 16 | 7,   # bit 23
                                  spec.PAGE_TAG << 24 | 1 << 16 | 1 << 14 | 7,   # bit 14
                                  spec.PAGE_TAG << 24 | 1 << 16 | 1 << 15 | 7,   # bit 15
                                  spec.PAGE_TAG << 24 | 2 << 16 | 16383,         # runs off the far end of the slots
                                  0xA8 << 24 | 1 << 16 | 7])                     # not the tag
def test_what_is_no_page_run_draws_nothing(word):
    pay, nv, nf = _mesh(1)
    d = _dmem([[word] + _place((0, 0, 5), 0, 0)])
    far = _far({7: (pay, nv, nf), 16383: (pay, nv, nf)})
    assert np.array_equal(gpu.render(d, far=far), gpu.render(_dmem([]), far=far))


def test_a_cart_mesh_is_never_a_page_and_no_far_memory_means_no_page():
    pay, nv, nf = _mesh(1)
    empty = gpu.render(_dmem([]), far=_far({}))
    d = _dmem([[spec.PAGE_TAG << 24 | 1 << 16 | 7] + _place((0, 0, 5), 0, spec.OBJ_CART)])
    assert np.array_equal(gpu.render(d, far=_far({7: (pay, nv, nf)})), empty)
    d = _dmem([[spec.PAGE_TAG << 24 | 1 << 16 | 7] + _place((0, 0, 5), 0, 0)])
    assert np.array_equal(gpu.render(d), empty)


def test_a_refused_page_draws_nothing_and_the_next_is_drawn():
    m1, m2 = _mesh(2), _mesh(3)
    d = _dmem([[spec.PAGE_TAG << 24 | 2 << 16 | 20] + _place((0, 0, 5), 0, 0)])
    only2 = _dmem([[spec.PAGE_TAG << 24 | 1 << 16 | 21] + _place((0, 0, 5), 0, 0)])
    for bad in ((m1[0], 0, m1[2]), (m1[0], 300, m1[2]), (m1[0], m1[1], 0), (m1[0] * 4, 200, 400)):
        far = _far({20: bad, 21: m2})
        assert np.array_equal(gpu.render(d, far=far), gpu.render(only2, far=far))


def test_the_switch_off_draws_nothing():
    pay, nv, nf = _mesh(1)
    d = _dmem([[spec.PAGE_TAG << 24 | 1 << 16 | 7] + _place((0, 0, 5), 0, 0)])
    far = _far({7: (pay, nv, nf)})
    on = gpu.render(list(d), far=far)
    spec.PAGES_ON = False
    try:
        off = gpu.render(list(d), far=far)
    finally:
        spec.PAGES_ON = True
    assert (on != off).any() and np.array_equal(off, gpu.render(_dmem([]), far=far))
