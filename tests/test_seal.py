"""THE SEAL (spec.REG_SEAL, frontier 39): one word of everything asked of
the machine and everything its program stored."""
from zeta import asm, cabinet, carts, spec, vm


def _prog(tmp_path, text):
    f = tmp_path / "p.zol"
    f.write_text(text)
    return asm.assemble(f)


def _run(name, pads):
    m = cabinet.VirtualMachine(cabinet.load_cart(carts.path(name)))
    seals = []
    for p in pads:
        m.frame(*p)
        seals.append(m.vm.dmem[spec.REG_SEAL])
    return m, seals


def test_the_fold_is_the_law_s_one_line():
    assert spec.seal_fold(0, 0, 0) == 0
    assert spec.seal_fold(1, 0, 0) == 32
    assert spec.seal_fold(0x80000000, 0, 0) == 16            # rotated, not shifted
    assert spec.seal_fold(0, 5, 7) == 12
    assert spec.seal_fold(0xFFFFFFFF, 0, 1) == 0             # mod 2^32


def test_a_bare_program_s_seal_is_its_latches_and_its_stores(tmp_path):
    """halt alone: five latched words a frame. One store more: one fold more."""
    m = vm.VM(_prog(tmp_path, "halt\n"))
    m.frame(3, 0, 9, 0)
    want = 0
    for a, v in ((spec.REG_FRAME, 0), (spec.REG_PAD, 3), (spec.REG_PAD2, 0),
                 (spec.REG_PAD3, 9), (spec.REG_PAD4, 0)):
        want = spec.seal_fold(want, a, v)
    assert m.seal == want
    m2 = vm.VM(_prog(tmp_path, "push 77\nstore 40\npush 5\npush 41\nstorei\nhalt\n"))
    m2.frame(3, 0, 9, 0)
    assert m2.seal == spec.seal_fold(spec.seal_fold(want, 40, 77), 41, 5)


def test_the_same_session_the_same_seals_and_one_bit_of_a_pad_not():
    pads = [cabinet.wiggle(f, 4) for f in range(24)]
    _, a = _run("quartet", pads)
    _, b = _run("quartet", pads)
    assert a == b and len(set(a)) == len(a)
    other = [list(p) for p in pads]
    other[10][3] ^= 0x800                                    # a button nothing reads
    _, c = _run("quartet", other)
    assert c[:10] == a[:10] and all(x != y for x, y in zip(c[10:], a[10:]))


def test_the_cell_is_the_machine_s():
    """sealed.zol stores a forgery every frame and aims the mover at the
    cell one frame in eight; what the frame leaves there is the fold."""
    m, seals = _run("sealed", [cabinet.wiggle(f, 4) for f in range(20)])
    assert 6201837 not in seals and 195948557 not in seals
    assert seals[-1] == m.vm.seal


def test_a_saved_machine_resumes_its_seal():
    """The seal is not in the state image, and need not be: at a frame's
    end the cell holds it."""
    pads = [cabinet.wiggle(f, 4) for f in range(30)]
    whole, seals = _run("sealed", pads)
    m, _ = _run("sealed", pads[:13])
    n = cabinet.VirtualMachine(cabinet.load_cart(carts.path("sealed")))
    n.restore(cabinet.VirtualMachine.unpack(m.pack()))
    rest = []
    for p in pads[13:]:
        n.frame(*p)
        rest.append(n.vm.dmem[spec.REG_SEAL])
    assert rest == seals[13:]


def test_a_trapped_frame_folds_nothing(tmp_path):
    m = vm.VM(_prog(tmp_path, "drop\nhalt\n"))             # underflow: a trap
    try:
        m.frame(1)
    except vm.Trap:
        pass
    held = m.seal
    m.frame(2)
    m.frame(3)
    assert m.trapped and m.seal == held
