"""carts/probes/cardrate.zol on the law: the probe's own arithmetic, before the glass is asked anything."""
import importlib.util
import re
import sys
from pathlib import Path

from zeta import cabinet, deploy

ROOT = Path(__file__).resolve().parents[1]


def _gen():
    spec_ = importlib.util.spec_from_file_location("gen_cardrate", ROOT / "carts" / "probes" / "gen_cardrate.py")
    g = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(g)
    return g


def test_the_probe_reads_checks_and_signs_its_results(tmp_path, monkeypatch):
    monkeypatch.setenv("CARDRATE_WORDS", "4096")              # (the modelled card's slot)
    g = _gen()
    z = g.build(tmp_path / "cardrate.zol")
    sym = {m.group(1): int(m.group(3)) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", z.read_text(), re.M)}
    m = cabinet.VirtualMachine(cabinet.load_cart(z))
    for _ in range(900):
        m.frame(0)
    d = m.vm.dmem
    assert d[sym["done"]] >= 150 and d[sym["bad"]] == 0, (d[sym["done"]], d[sym["bad"]])   # (a read every five frames)
    (tmp_path / "r.bin").write_bytes(b"".join(int(w).to_bytes(4, "little") for w in m.vm.sd[g.RESULT_SLOT][:64]))
    r = g.read(tmp_path / "r.bin")
    assert r["written"] and r["sum_ok"] and r["by_wait_sum_ok"] and r["reads"] >= 64 and r["words_wrong"] == 0, r
    # (build 109: the waits in turn -- 4, then 3 -- and the modelled card never misses)
    assert r["by_wait"][4]["reads"] == 64 and r["by_wait"][3]["reads"] >= 1 and all(v["blocks_wrong"] == 0 for v in r["by_wait"].values())
    assert g.pattern(5) == (5 * g.K + g.C) & 0xFFFFFFFF


def test_the_manifest_declares_the_stream_deferred_and_the_tape_last():
    slots = deploy.manifests(menu=True)["data.json"]["data"]["data_slots"]
    s5 = [s for s in slots if s["id"] == 5][0]
    assert s5["deferload"] is True and s5["filename"] == "stream.bin" and not s5["required"]
    assert [s for s in slots if s["id"] == 6][0]["filename"] == "sdprobe.bin"
    assert slots[-1]["name"] == "Tape" and len({s["id"] for s in slots}) == len(slots)
