"""FIGURES (spec.OBJ_FIGURE, spec.OBJ_PART): the law.

A part is a mesh turned and placed twice: by itself, then by its body. So a part with no turn and no place of its own is the
picture of that mesh listed with the BODY's turns and place, and a part under a body with no turns is the picture of that mesh
listed at the two places added. Its pixels are the body's. A figure's parts come out of the far memory and take no places in
the list.
"""
import numpy as np
import pytest

from zeta import gpu, spec
from zeta.forge import ONE
from test_pages import MESH_AT, _mesh, _far, _dmem, _place

M = 300                                              # the figure's two cells
RECS = 9000 * spec.PAGE_WORDS                        # where its part records stand in the far memory


def _figure(parts, body, pages, flags=0, extra=()):
    """parts: [(first word, at, ang, flags)], body: (at, ang) -> (dmem, far)"""
    d = _dmem([[M] + _place(body[0], body[1], spec.OBJ_FIGURE | flags)] + list(extra))
    d[M], d[M + 1] = len(parts), RECS
    far0 = _far(pages)
    rec = [int(x) & 0xFFFFFFFF for p in parts for x in [p[0]] + _place(p[1], p[2], p[3])]

    def far(addrs):
        a = np.asarray(addrs); out = far0(a)
        m = (a >= RECS) & (a < RECS + len(rec))
        out[m] = np.array(rec, np.int64)[a[m] - RECS]
        return out
    return d, far


def _plain(items, pages=None):
    """items: [(first word, at, ang, flags)] as ordinary list records"""
    return _dmem([[w] + _place(at, ang, fl) for w, at, ang, fl in items]), _far(pages or {})


PAGE = lambda slot: spec.PAGE_TAG << 24 | 1 << 16 | slot
TURNS = [0, 200, 37 << 10, 900 << 20, 123 | 45 << 10 | 678 << 20]


@pytest.mark.parametrize("ang", TURNS)
def test_a_part_with_no_turn_or_place_of_its_own_is_the_mesh_under_the_bodys(ang):
    m1 = _mesh(1)
    d, far = _figure([(PAGE(7), (0, 0, 0), 0, spec.OBJ_PART)], ((0.3, -0.2, 4.5), ang), {7: m1})
    a = gpu.render(d, far=far)
    d2, far2 = _plain([(PAGE(7), (0.3, -0.2, 4.5), ang, 0)], {7: m1})
    b = gpu.render(d2, far=far2)
    assert (b != b[0, 0]).any() and np.array_equal(a, b)
    assert d[spec.VIS_BASE] == d2[spec.VIS_BASE] > 0


@pytest.mark.parametrize("ang", TURNS)
def test_a_part_under_a_body_with_no_turns_is_the_mesh_at_the_two_places_added(ang):
    m1, m2 = _mesh(1), _mesh(2)
    # (places in eighths: exact in Q16.16, so "added" means added)
    parts = [(PAGE(7), (0.375, 0.125, 0.25), ang, spec.OBJ_PART), (PAGE(8), (-0.5, 0.25, -0.125), 77, spec.OBJ_PART | spec.OBJ_CULL)]
    d, far = _figure(parts, ((0.125, -0.25, 4.0), 0), {7: m1, 8: m2})
    a = gpu.render(d, far=far)
    d2, far2 = _plain([(PAGE(7), (0.5, -0.125, 4.25), ang, 0), (PAGE(8), (-0.375, 0.0, 3.875), 77, spec.OBJ_CULL)], {7: m1, 8: m2})
    b = gpu.render(d2, far=far2)
    assert gpu.LAST["part_n"] == 0 and np.array_equal(a, b)
    gpu.render(d, far=far)
    assert gpu.LAST["part_n"] == 2
    assert d[spec.VIS_BASE] == d2[spec.VIS_BASE] + d2[spec.VIS_BASE + 1] > 0        # the parts' pixels are the body's


def test_parts_take_no_places_in_the_list():
    m1, m2 = _mesh(1), _mesh(2)
    after = [[MESH_AT] + _place((0.9, 0.5, 6), 0, 0)]
    parts = [(PAGE(7), (0, 0, 0), 0, spec.OBJ_PART)] * 3
    d, far = _figure(parts, ((-0.6, 0, 4), 0), {7: m1}, extra=after)
    d[MESH_AT:MESH_AT + 2 + len(m2[0])] = [m2[1], m2[2]] + m2[0]
    gpu.render(d, far=far)
    assert d[spec.VIS_BASE] > 0 and d[spec.VIS_BASE + 1] > 0 and d[spec.VIS_BASE + 2] == 0   # the object after the figure is list place 1


def test_one_outline_round_the_figure_none_between_its_parts():
    m1, m2 = _mesh(1), _mesh(2)
    parts = [(PAGE(7), (0, 0, 0), 0, spec.OBJ_PART | spec.OBJ_EDGE), (PAGE(8), (0.25, 0, 0), 0, spec.OBJ_PART | spec.OBJ_EDGE)]
    d, far = _figure(parts, ((0, 0, 4), 0), {7: m1, 8: m2})
    fig = gpu.render(d, far=far)
    d2, far2 = _plain([(PAGE(7), (0, 0, 4), 0, spec.OBJ_EDGE), (PAGE(8), (0.25, 0, 4), 0, spec.OBJ_EDGE)], {7: m1, 8: m2})
    two = gpu.render(d2, far=far2)
    assert (fig != two).any()                                   # two objects draw a line where they meet; one figure does not
    d3, far3 = _figure([(p[0], p[1], p[2], spec.OBJ_PART) for p in parts], ((0, 0, 4), 0), {7: m1, 8: m2})
    bare = gpu.render(d3, far=far3)
    n_fig, n_two = int((fig != bare).any(2).sum()), int((two != bare).any(2).sum())
    assert 0 < n_fig < n_two                                    # fewer outline pixels: only the figure's own rim


def test_a_part_listed_in_the_data_memory_follows_the_object_before_it():
    m1, m2 = _mesh(1), _mesh(2)
    d, far = _plain([(PAGE(7), (0.25, 0, 4), 300, 0), (PAGE(8), (0, 0, 0), 0, spec.OBJ_PART)], {7: m1, 8: m2})
    a = gpu.render(d, far=far)
    d2, far2 = _plain([(PAGE(7), (0.25, 0, 4), 300, 0), (PAGE(8), (0.25, 0, 4), 300, 0)], {7: m1, 8: m2})
    b = gpu.render(d2, far=far2)
    assert np.array_equal(a, b) and d[spec.VIS_BASE] == d2[spec.VIS_BASE] + d2[spec.VIS_BASE + 1] and d[spec.VIS_BASE + 1] == 0


def test_what_draws_nothing():
    m1 = _mesh(1)
    empty = gpu.render(_dmem([]), far=_far({}))
    # a part with no body before it
    d, far = _plain([(PAGE(7), (0, 0, 4), 0, spec.OBJ_PART)], {7: m1})
    assert np.array_equal(gpu.render(d, far=far), empty)
    # a figure's record that is not a part
    d, far = _figure([(PAGE(7), (0, 0, 0), 0, 0)], ((0, 0, 4), 0), {7: m1})
    assert np.array_equal(gpu.render(d, far=far), empty)
    # a figure whose first word is no address; a figure with no far memory
    d, far = _figure([(PAGE(7), (0, 0, 0), 0, spec.OBJ_PART)], ((0, 0, 4), 0), {7: m1})
    assert np.array_equal(gpu.render(list(d)), empty)
    d[spec.OL_BASE + 1] = 0xFFFFFFFF
    assert np.array_equal(gpu.render(d, far=far), empty)
    # the bits on a textured object or a cart mesh are not these bits
    assert spec.figure_bits(spec.OBJ_FIGURE | spec.OBJ_TEX) == 0 and spec.figure_bits(spec.OBJ_PART | spec.OBJ_CART) == 0


def test_a_frame_draws_at_most_figure_parts_parts():
    m1 = _mesh(1)
    n = spec.FIGURE_PARTS + 1
    last = (PAGE(8), (0, 0, 0), 0, spec.OBJ_PART)
    d, far = _figure([(PAGE(9), (0, 0, 0), 0, spec.OBJ_PART)] * (n - 1) + [last], ((0, 0, 4), 0), {8: m1})   # (page 9 is empty: refused)
    empty = gpu.render(_dmem([]), far=_far({}))
    assert np.array_equal(gpu.render(d, far=far), empty)        # the 128th is not drawn
    d, far = _figure([(PAGE(9), (0, 0, 0), 0, spec.OBJ_PART)] * (n - 2) + [last], ((0, 0, 4), 0), {8: m1})
    assert not np.array_equal(gpu.render(d, far=far), empty)    # the 127th is


def test_the_switch_off_moves_the_picture():
    m1 = _mesh(1)
    d, far = _figure([(PAGE(7), (0.2, 0, 0), 100, spec.OBJ_PART)], ((0, 0, 4), 50), {7: m1})
    on = gpu.render(list(d), far=far)
    spec.FIGURES_ON = False
    try:
        off = gpu.render(list(d), far=far)
    finally:
        spec.FIGURES_ON = True
    assert (on != off).any()


def _lit(d):
    """a light table that tells directions apart: the level is the index's low five bits"""
    tab = 2000
    d[spec.LIGHT_TAB] = tab
    for w in range(spec.LIGHT_TAB_WORDS):
        d[tab + w] = sum(((4 * w + b) * 7 % (spec.LIGHT_FULL + 1)) << (8 * b) for b in range(4))
    return d


@pytest.mark.parametrize("own, body", [(0, 300), (300, 0), (0, 123 | 45 << 10 | 678 << 20)])
def test_a_lit_part_is_lit_by_its_heading_and_its_bodys(own, body):
    m1 = _mesh(1, attr=True)                         # (the corner word is the normal)
    fl = spec.OBJ_LIT | spec.OBJ_GOURAUD
    d, far = _figure([(PAGE(7), (0, 0, 0), own, spec.OBJ_PART | fl)], ((0.25, -0.25, 4.5), body), {7: m1})
    a = gpu.render(_lit(d), far=far)
    turn = (own & 1023) + (body & 1023) & 1023 | body & ~1023 | own & ~1023
    d2, far2 = _plain([(PAGE(7), (0.25, -0.25, 4.5), turn, fl)], {7: m1})
    b = gpu.render(_lit(d2), far=far2)
    assert (b != b[0, 0]).any() and np.array_equal(a, b)
    # and it is the heading that does it: the same part under a body turned otherwise is lit otherwise
    # (only where one of the two has no turn: two turns in a row and one turn by the sum place a corner a hair apart)
    if own == 0:
        d3, far3 = _figure([(PAGE(7), (0, 0, 0), own, spec.OBJ_PART | fl)], ((0.25, -0.25, 4.5), body ^ 512), {7: m1})
        d4, far4 = _plain([(PAGE(7), (0.25, -0.25, 4.5), turn ^ 512, fl)], {7: m1})
        c = gpu.render(_lit(d3), far=far3)
        assert np.array_equal(c, gpu.render(_lit(d4), far=far4)) and (c != a).any()


def test_the_light_turns_by_the_sum_of_the_two_headings(monkeypatch):
    m1 = _mesh(1, attr=True); seen = set(); real = spec.light_of
    monkeypatch.setattr(spec, "light_of", lambda w, dm, yaw=0: (seen.add(yaw), real(w, dm, yaw))[1])
    fl = spec.OBJ_LIT | spec.OBJ_GOURAUD
    d, far = _figure([(PAGE(7), (0, 0, 0), 700 | 5 << 10, spec.OBJ_PART | fl)], ((0, 0, 4.5), 600 | 9 << 20), {7: m1})
    gpu.render(_lit(d), far=far)
    assert seen == {(700 + 600) & 1023}


# ---- A FIGURE'S LOOK (spec.figure_look, LAW58) ----
TINT = spec.OBJ_OTINT | 31 << 27 | 9 << 22 | 4 << 17
SEL = lambda k: k << spec.EDGE_SEL_SHIFT


def _look_parts(extra=0, ang=0):
    return [(PAGE(7), (0, 0, 0), 100 | ang, spec.OBJ_PART | extra), (PAGE(8), (0.3, 0.1, 0), 40 | ang, spec.OBJ_PART | spec.OBJ_CULL | extra)]


def _pal(d):
    d[spec.EDGE_RGB] = 0x20FF40; d[spec.EDGE_PAL] = 31 << 10 | (31 << 5) << 16; d[spec.EDGE_PAL + 1] = 31
    return d


def test_a_figures_light_is_its_parts_light():
    pg = {7: _mesh(1), 8: _mesh(2)}
    d, far = _figure(_look_parts(), ((0, 0, 4), 70), pg, flags=TINT)
    a = gpu.render(d, far=far)
    d2, far2 = _figure(_look_parts(TINT), ((0, 0, 4), 70), pg)
    b = gpu.render(d2, far=far2)
    d3, far3 = _figure(_look_parts(), ((0, 0, 4), 70), pg)
    bare = gpu.render(d3, far=far3)
    assert np.array_equal(a, b) and (a != bare).any()
    # the figure's light stands in place of a part's own
    d4, far4 = _figure(_look_parts(spec.OBJ_OTINT | 3 << 27 | 30 << 22), ((0, 0, 4), 70), pg, flags=TINT)
    assert np.array_equal(gpu.render(d4, far=far4), a)


@pytest.mark.parametrize("sel", [0, 1, 2, 3])
def test_a_figures_outline_and_its_colour_are_its_parts(sel):
    pg = {7: _mesh(1), 8: _mesh(2)}
    d, far = _figure(_look_parts(ang=SEL(1)), ((0, 0, 4), 70 | SEL(sel)), pg, flags=spec.OBJ_EDGE)
    a = gpu.render(_pal(d), far=far)
    d2, far2 = _figure(_look_parts(spec.OBJ_EDGE, SEL(sel)), ((0, 0, 4), 70), pg)
    b = gpu.render(_pal(d2), far=far2)
    d3, far3 = _figure(_look_parts(ang=SEL(1)), ((0, 0, 4), 70 | SEL(sel)), pg)
    bare = gpu.render(_pal(d3), far=far3)
    assert np.array_equal(a, b) and (a != bare).any()


def test_a_figure_with_neither_bit_leaves_its_parts_their_own_words():
    pg = {7: _mesh(1), 8: _mesh(2)}
    own = _look_parts(spec.OBJ_EDGE | TINT, SEL(2))
    d, far = _figure(own, ((0, 0, 4), 70 | SEL(3)), pg, flags=31 << 27)       # (light bits with no OBJ_OTINT, a colour with no OBJ_EDGE: unsaid)
    a = gpu.render(_pal(d), far=far)
    spec.FIGURE_LOOK = False
    try:
        b = gpu.render(_pal(list(d)), far=far)
    finally:
        spec.FIGURE_LOOK = True
    assert np.array_equal(a, b)


def test_a_part_listed_after_a_figure_keeps_its_own_words():
    pg = {7: _mesh(1), 8: _mesh(2)}
    listed = [[PAGE(8)] + _place((0.5, 0, 0), 0, spec.OBJ_PART)]
    d, far = _figure(_look_parts()[:1], ((0, 0, 4), 70 | SEL(2)), pg, flags=TINT | spec.OBJ_EDGE, extra=listed)
    a = gpu.render(_pal(d), far=far)
    d2, far2 = _figure(_look_parts(TINT | spec.OBJ_EDGE, SEL(2))[:1], ((0, 0, 4), 70), pg, extra=listed)
    assert np.array_equal(a, gpu.render(_pal(d2), far=far2))
    d3, far3 = _figure(_look_parts()[:1], ((0, 0, 4), 70 | SEL(2)), pg, flags=TINT | spec.OBJ_EDGE,
                       extra=[[PAGE(8)] + _place((0.5, 0, 0), SEL(2), spec.OBJ_PART | TINT | spec.OBJ_EDGE)])
    assert (a != gpu.render(_pal(d3), far=far3)).any()


def test_the_look_switched_off_moves_the_picture():
    pg = {7: _mesh(1), 8: _mesh(2)}
    d, far = _figure(_look_parts(), ((0, 0, 4), 70 | SEL(2)), pg, flags=TINT | spec.OBJ_EDGE)
    on = gpu.render(_pal(list(d)), far=far)
    spec.FIGURE_LOOK = False
    try:
        off = gpu.render(_pal(list(d)), far=far)
    finally:
        spec.FIGURE_LOOK = True
    assert (on != off).any()


@pytest.mark.parametrize("mat", [1, 2, 3])
def test_a_figures_material_is_its_parts(mat):
    pg = {7: _mesh(1), 8: _mesh(2)}
    T = 9000

    def mats(d):
        d[spec.MAT_SRC] = T
        d[T:T + spec.MAT_WORDS] = [((i * 7 + m * 5) % 32) << 10 | ((31 - i) % 32) << 5 | (i * 3 + m) % 32 for m in range(3) for i in range(32)]
        return d
    d, far = _figure(_look_parts(1 << spec.OBJ_MAT_SHIFT), ((0, 0, 4), 70), pg, flags=mat << spec.OBJ_MAT_SHIFT)
    a = gpu.render(mats(d), far=far)
    d2, far2 = _figure(_look_parts(mat << spec.OBJ_MAT_SHIFT), ((0, 0, 4), 70), pg)
    assert np.array_equal(a, gpu.render(mats(d2), far=far2))
    d3, far3 = _figure(_look_parts(1 << spec.OBJ_MAT_SHIFT), ((0, 0, 4), 70), pg)          # (the figure names none: the parts' own)
    c = gpu.render(mats(d3), far=far3)
    assert (a != c).any() == (mat != 1)
