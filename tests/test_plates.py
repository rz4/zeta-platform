"""test_plates.py -- spec.PLATE_BASE: images with depth, placed and tested."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zeta import cabinet, carts, gpu, spec  # noqa: E402

BG = spec.display_rgb(spec.CLEAR_RGB)


def _far(words):
    """a far reader over a dict"""
    return lambda a: np.vectorize(lambda x: words.get(int(x), 0))(a).astype(np.int64)


def _lay(plates, words, z0=spec.ZFAR):
    d = [0] * spec.DMEM_WORDS
    d[spec.PLATE_BASE] = len(plates)
    for i, (a, x, y, w, h, st) in enumerate(plates):
        o = spec.PLATE_BASE + 1 + i * spec.PLATE_WORDS
        d[o:o + 4] = [a, ((y & 0xFFFF) << 16) | (x & 0xFFFF), (h << 16) | w, st]
    fb = np.zeros((spec.H, spec.W, 3), np.uint8)
    zbuf = np.full((spec.H, spec.W), z0, np.int64)
    shade = np.ones((spec.H, spec.W), bool)
    n = gpu.lay_plates(fb, zbuf, shade, d, _far(words))
    return fb, zbuf, shade, n, d


def _img(w, h, z=100, c=0x7FFF, at=0):
    return {at + i: (z << 16) | c for i in range(w * h)}


def test_a_plate_is_where_it_was_put():
    fb, zbuf, shade, n, _ = _lay([(0, 10, 20, 8, 4, 0)], _img(8, 4))
    assert n == 32
    assert (fb[20:24, 10:18] == 255).all() and (zbuf[20:24, 10:18] == 100).all()
    assert not shade[20:24, 10:18].any()                 # unshadowed
    assert fb.sum() == 32 * 3 * 255 and shade.sum() == spec.W * spec.H - 32


def test_it_hangs_off_every_edge():
    w = {i: (50 << 16) | (i & 0x7FFF) for i in range(40 * 40)}
    fb, zbuf, _, n, _ = _lay([(0, -10, -15, 40, 40, 0)], w)
    assert n == 30 * 25
    assert int(zbuf[0, 0]) == 50
    # glass (0, 0) is the plate's (10, 15)
    c = (15 * 40 + 10) & 0x7FFF
    assert tuple(fb[0, 0]) == tuple(((c >> s & 31) << 3) | ((c >> s & 31) >> 2) for s in (10, 5, 0))
    _, _, _, n, _ = _lay([(0, spec.W - 5, spec.H - 7, 40, 40, 0)], w)
    assert n == 5 * 7
    _, _, _, n, _ = _lay([(0, spec.W, 0, 40, 40, 0)], w)
    assert n == 0


def test_the_clear_bit_and_the_depth_test():
    w = _img(4, 1)
    w[1] |= spec.PLATE_CLEAR
    fb, _, _, n, _ = _lay([(0, 0, 0, 4, 1, 0)], w)
    assert n == 3 and fb[0, 1].sum() == 0
    _, _, _, n, _ = _lay([(0, 0, 0, 4, 1, 0)], _img(4, 1, z=100), z0=99)
    assert n == 0                                        # farther than what is there
    _, _, _, n, _ = _lay([(0, 0, 0, 4, 1, 0)], _img(4, 1, z=100), z0=100)
    assert n == 4                                        # equal passes, as a face's


def test_a_stride_shows_part_of_a_wider_image():
    w = {y * 10 + x: (5 << 16) | (y * 10 + x) for y in range(4) for x in range(10)}
    fb, _, _, n, _ = _lay([(0, 0, 0, 3, 4, 10)], w)
    assert n == 12
    assert int(fb[2, 2, 2]) >> 3 == 22 & 31              # row 2, column 2: word 22


def test_the_far_address_wraps():
    top = spec.FAR_WORDS
    w = {top - 2: (5 << 16) | 1, top - 1: (5 << 16) | 2, 0: (5 << 16) | 3, 1: (5 << 16) | 4}
    fb, _, _, n, _ = _lay([(top - 2, 0, 0, 4, 1, 0)], w)
    assert n == 4 and [int(fb[0, x, 2]) >> 3 for x in range(4)] == [1, 2, 3, 4]


def test_what_is_refused():
    ok = (0, 5, 5, 4, 4, 0)
    bad = [(spec.FAR_WORDS, 5, 5, 4, 4, 0), (0, 1024, 5, 4, 4, 0), (0, 5, -1024, 4, 4, 0),
           (0, 5, 5, 1024, 4, 0), (0, 5, 5, 4, 1024, 0), (0, 5, 5, 4, 4, 4096),
           (0, 5, 5, 0, 4, 0), (0, 5, 5, 4, 0, 0)]
    for b in bad:
        d = _lay([b], {})[4]
        assert spec.plates(d) == [], b
    assert len(spec.plates(_lay([ok], {})[4])) == 1
    assert spec.plates(_lay([(0, -1023, 1023, 1023, 1023, 4095)], {})[4]) \
        == [(0, -1023, 1023, 1023, 1023, 4095, False)]
    d = _lay([ok] * 4, {})[4]
    d[spec.PLATE_BASE] = 9
    assert len(spec.plates(d)) == spec.PLATE_MAX


def test_later_plates_are_tested_against_earlier():
    w = dict(_img(4, 4, z=100, c=1, at=0))
    w.update(_img(4, 4, z=200, c=2, at=100))
    w.update(_img(4, 4, z=100, c=3, at=200))
    fb, _, _, _, _ = _lay([(0, 0, 0, 4, 4, 0), (100, 2, 0, 4, 4, 0), (200, 0, 2, 4, 4, 0)], w)
    assert int(fb[0, 3, 2]) >> 3 == 1        # the farther one lost
    assert int(fb[0, 5, 2]) >> 3 == 2        # ...and shows where nothing stood
    assert int(fb[3, 0, 2]) >> 3 == 3        # equal depth: the later one


def test_a_face_is_tested_against_a_plate_both_ways():
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("placed")))
    front = behind = 0
    for f in range(40):
        m.frame(0)
        if f < 2:
            continue
        d = list(m.vm.dmem)
        on = np.asarray(gpu.render(list(d), m._cram, m._tex, far=m._far_words)).astype(int)
        d2 = list(d); d2[spec.PLATE_BASE] = 0
        off = np.asarray(gpu.render(d2, m._cram, m._tex, far=m._far_words)).astype(int)
        d3 = list(d); d3[spec.OL_BASE] = 0
        only = np.asarray(gpu.render(d3, m._cram, m._tex, far=m._far_words)).astype(int)
        both = (off != BG).any(axis=2) & (only != BG).any(axis=2)
        behind += int((both & (on == only).all(axis=2) & (on != off).any(axis=2)).sum())
        front += int((both & (on == off).all(axis=2) & (on != only).any(axis=2)).sum())
    assert front > 1000 and behind > 300, (front, behind)


def test_no_cart_but_the_two_witnesses_lists_a_plate():
    for name in carts.names():
        if name in ("placed", "relief"):
            continue
        m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
        for _ in range(3):
            m.frame(0)
        assert m.vm.dmem[spec.PLATE_BASE] == 0, name


def _lit(words, tab=None, w=4, h=1):
    d = [0] * spec.DMEM_WORDS
    d[spec.PLATE_BASE] = 1
    d[spec.PLATE_BASE + 1:spec.PLATE_BASE + 5] = [0, 0, (h << 16) | w, spec.PLATE_LIT]
    if tab is not None:
        d[spec.LIGHT_TAB] = 9000
        d[9000:9064] = tab
    fb = np.zeros((spec.H, spec.W, 3), np.uint8)
    zbuf = np.full((spec.H, spec.W), spec.ZFAR, np.int64)
    gpu.lay_plates(fb, zbuf, np.ones((spec.H, spec.W), bool), d, _far(words))
    return fb, d


def test_a_lit_plate_is_two_words_a_pixel_and_a_level_from_the_table():
    white = (7 << 16) | 0x7FFF
    words = {0: white, 1: 0, 2: white, 3: 1, 4: white, 5: 255, 6: white, 7: 0xAB00 | 2}
    tab = [0] * 64
    tab[0] = (40 << 24) | (16 << 16) | (8 << 8) | 0       # levels 0, 8, 16, and 40 (read as 32)
    tab[63] = 32 << 24                                    # level 255: full
    fb, d = _lit(words, tab)
    assert spec.plates(d) == [(0, 0, 0, 4, 1, 8, True)]   # the stride, left 0, is 2w
    five = [int(fb[0, x, 0]) >> 3 for x in range(4)]
    assert five == [0, (31 * 8) >> 5, 31, (31 * 16) >> 5]
    # ...only the low byte of the second word is read (pixel 3's is 0xAB02)


def test_with_no_table_a_lit_plate_is_its_own_colour():
    white = (7 << 16) | 0x7FFF
    fb, _ = _lit({0: white, 1: 5, 2: white, 3: 9, 4: white, 5: 0, 6: white, 7: 0})
    assert [int(fb[0, x, 0]) for x in range(4)] == [255] * 4


def test_a_level_past_full_is_full():
    white = (7 << 16) | 0x7FFF
    tab = [0xFFFFFFFF] * 64
    fb, _ = _lit({2 * i: white for i in range(4)}, tab)
    assert [int(fb[0, x, 1]) for x in range(4)] == [255] * 4
