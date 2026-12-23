"""The cart's queue: every word lands, at the bridge's own top speed, however the file's blocks are ordered."""
import random
import shutil
import subprocess

import pytest

from zeta import silicon, spec

pytestmark = pytest.mark.skipif(shutil.which("verilator") is None, reason="no verilator")


@pytest.fixture(scope="module")
def cart(tmp_path_factory):
    rng = random.Random(1)
    n = spec.IMEM_WORDS + spec.DMEM_WORDS + 16384
    p = tmp_path_factory.mktemp("delivery") / "cart.zbin"
    p.write_bytes(rng.randbytes(4 * n))
    return p


def run(cart, *args):
    r = subprocess.run([str(silicon.delivery_sim()), str(cart), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout


@pytest.mark.parametrize("args", [(32,), (24,), (32, 0, 1)])     # 32 bclks a word is the bridge's best (64 bits, 2 an edge)
def test_every_word_lands(cart, args):
    rc, out = run(cart, *args)
    assert rc == 0, out


def test_the_check_can_fail(cart):
    """Faster than the program's SRAM can be written, the queue overflows and the bench must say so."""
    rc, out = run(cart, 12)
    assert rc == 1 and "DELIVERY FAIL" in out, out


def test_the_loader_signs_and_releases():
    """pocket/tb_loader: early allcomplete, a gap mid-file, foreign writes, the signature, a late word. (Only `zeta
    deploy` ran it, and it had been failing on a stale count.)"""
    assert silicon.loader_check() == 0
