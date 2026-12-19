"""The ledger (zeta/ledger.py, silicon/ledger.json) names only memories the RTL declares, in the ledger's own
terms -- a ledger that is wrong about what exists is wrong about what is free."""
from zeta import ledger


def test_every_entry_is_in_the_rtl():
    assert ledger.check() == []


def test_a_memory_that_must_survive_exists_in_every_phase():
    e = {"name": "x|y", "phases": ["geom"], "lifetime": "persistent"}
    assert all(ledger.exists_in(e, p) for p in ledger.PHASES)
    e = {"name": "x|y", "phases": ["geom"], "lifetime": "frame"}
    assert [p for p in ledger.PHASES if ledger.exists_in(e, p)] == ["geom"]


def test_the_vertex_cache_is_leased_and_the_band_is_idle_while_the_vm_runs():
    by = {e["name"]: e for e in ledger.load()}
    assert by["zseq|vc"]["phases"] == ["vm", "geom"]              # the geometry's, and the VM's lease (build 127)
    assert by["zseq|vc"]["lifetime"] == "frame"                    # ...and nobody's from one frame to the next
    assert not ledger.exists_in(by["zgpu|zmem"], "vm")             # the band: the next lease's candidate
    assert ledger.exists_in(by["zgpu|tmem"], "vm")          # texture pages persist (spec.py)
    assert ledger.exists_in(by["zmesh|vmem"], "vm")         # a trapped frame draws it again
