"""zeta/needs.py: the oldest core a cart runs on, read off its words."""
from zeta import asm, carts, needs, spec


def test_a_plain_cart_runs_on_any_core():
    assert needs.of_cart(asm.assemble(carts.path("bounce")))[0] == needs.FLOOR


def test_each_instruction_set_names_its_build():
    for name, build in needs.SINCE.items():
        code, imm = spec.OPS[name]
        assert needs.of_words([code << 24])[0] == build, name


def test_the_far_memorys_witness_needs_126():
    want, why = needs.of_cart(asm.assemble(carts.path("farword")))
    assert want == 126 and any(w.startswith("ldf") for w in why)


def test_a_program_in_the_cart_needs_125():
    store = spec.OPS["store"][0] << 24 | spec.VPM_BASE
    assert needs.of_words([store])[0] == needs.VPM_SINCE


def test_the_lease_witness_needs_127():
    from zeta import cabinet, needs
    from pathlib import Path
    p = Path(__file__).resolve().parent.parent / "carts" / "witness" / "lease.zol"
    want, why = needs.of_cart(cabinet.load_cart(p), p)
    assert want == 127 and any(w.startswith("ldg") for w in why)
