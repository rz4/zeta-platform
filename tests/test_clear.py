"""THE CLEAR'S COLOUR (spec.CLEAR_SET, frontier 40)."""
import numpy as np

from zeta import cabinet, carts, spec


def test_zero_is_the_constant_and_every_old_cart_reads_as_it_did():
    assert spec.clear_rgb([0] * spec.DMEM_WORDS) == spec.CLEAR_RGB
    d = [0] * spec.DMEM_WORDS
    d[spec.CLEAR_SET] = 0xFF000000                 # the top byte is not colour
    assert spec.clear_rgb(d) == spec.CLEAR_RGB
    d[spec.CLEAR_SET] = 1                          # black on the glass
    assert spec.display_rgb(spec.clear_rgb(d)) == (0, 0, 0)
    for name in carts.names():                     # nobody set it by accident
        if name != "sky":
            assert spec.CLEAR_SET not in cabinet.load_cart(carts.path(name)).get("dmem", {})


def test_the_glass_behind_the_cubes_is_the_cell():
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path("sky")))
    for f in range(16):
        m.frame(0)
        want = spec.display_rgb(spec.clear_rgb(m.vm.dmem))
        fb = m.framebuffer()
        assert tuple(int(c) for c in fb[280, 160]) == want, f
        assert int((fb == np.array(want, np.uint8)).all(axis=2).sum()) > 80000
