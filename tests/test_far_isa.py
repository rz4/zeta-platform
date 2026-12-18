"""ISA generation 5 (build 126, spec.OPS: ldf, stf): the far memory a word at a time, from the program."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zeta import asm, cabinet, spec  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _run(tmp_path, lines, frames=1):
    p = tmp_path / "t.zol"
    p.write_text("\n".join(lines) + "\n")
    m = cabinet.VirtualMachine(asm.assemble(p))
    for _ in range(frames):
        try:
            m.frame(0)
        except Exception:
            pass
    return m


def test_witness_is_green():
    m = cabinet.VirtualMachine(asm.assemble(ROOT / "carts/witness/farword.zol"))
    for _ in range(12):
        m.frame(0)
    assert not m.vm.trapped and m.vm.far.get(777) == 10 and m.vm.dmem[m.vm.dmem.index(0x00C040)] == 0x00C040


def test_ldf_stf(tmp_path):
    m = _run(tmp_path, ["push 1234", "push 99", "stf", "push 99", "ldf", "store 2000", "push 5", "ldf", "store 2001", "halt"])
    assert m.vm.far[99] == 1234 and m.vm.dmem[2000] == 1234 and m.vm.dmem[2001] == 0


def test_traps(tmp_path):
    top = ["push 4096", "push 4096", "mul"]                         # (FAR_WORDS: past a push's 24 bits)
    assert _run(tmp_path, top + ["ldf", "halt"]).vm.trapped
    assert _run(tmp_path, ["push 1"] + top + ["stf", "halt"]).vm.trapped
    assert _run(tmp_path, ["ldf", "halt"]).vm.trapped                # (nothing on the stack)
    assert _run(tmp_path, ["push 3", "stf", "halt"]).vm.trapped      # (one, not two)
    assert not _run(tmp_path, top + ["push 1", "sub", "ldf", "halt"]).vm.trapped
