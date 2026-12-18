"""ISA generation 4 (spec.OPS: sinq): the quarter-wave sine from a cart's own table, the same value to the bit as the
routine it stands for (TND's SINE), at every angle and its wraps; out of DMEM it traps."""
import math

import pytest

from zeta import asm, spec, vm

ONE = 1 << 16
TABLE = [int(round(math.sin(i * 2 * math.pi / 1024) * ONE)) & spec.WORD_MASK for i in range(257)]


def _long(a):
    a &= 1023
    i = a & 255
    if a & 256:
        i = 256 - i
    v = TABLE[i]
    return (0 - v) & spec.WORD_MASK if a & 512 else v


def _run(lines, tmp, table_at=100):
    src = tmp / "p.zol"
    src.write_text("\n".join([f".data {table_at} " + " ".join(str(w) for w in TABLE)] + lines + ["halt"]) + "\n")
    m = vm.VM(asm.assemble(src))
    m.frame(0)
    return m


def test_sinq_is_the_routine(tmp_path):
    angles = list(range(-2048, 3072, 7)) + [0, 255, 256, 257, 511, 512, 767, 768, 1023, 1024, -1, (1 << 23) - 1]
    lines = []
    for n, a in enumerate(angles):
        lines += [f"push {a}", "sinq 100", f"store {2000 + n}"]
    m = _run(lines, tmp_path)
    assert not m.trapped
    assert [m.dmem[2000 + n] for n in range(len(angles))] == [_long(a) for a in angles]


def _traps(lines, tmp):
    try:
        return _run(lines, tmp).trapped
    except vm.Trap:
        return True


def test_sinq_traps_past_dmem(tmp_path):
    assert not _traps(["push 0", f"sinq {spec.DMEM_WORDS - 1}"], tmp_path)      # (index 0: the last word -- fine)
    assert _traps(["push 128", f"sinq {spec.DMEM_WORDS - 1}"], tmp_path)        # (index 128: past the end)
    assert _traps(["sinq 100"], tmp_path)                                         # (nothing on the stack)
