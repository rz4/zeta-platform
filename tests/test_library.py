"""the library core (zeta/library.py): a second core beside Zeta's, whose games are instance files"""
import json

from zeta import deploy, library


def slots():
    return {s["id"]: s for s in library.manifests()["data.json"]["data"]["data_slots"]}


def test_old_core_untouched():
    old = deploy.MANIFESTS["data.json"]["data"]["data_slots"]
    library.manifests()
    assert deploy.MANIFESTS["data.json"]["data"]["data_slots"] == old
    assert deploy.MANIFESTS["core.json"]["core"]["metadata"]["shortname"] == deploy.CORENAME


def test_ids_are_the_old_cores():
    """every cart runs unchanged: each id the old core declares is declared here at the same address"""
    new = slots()
    for s in deploy.MANIFESTS["data.json"]["data"]["data_slots"]:
        assert new[s["id"]]["address"] == s["address"], s["name"]
        assert bool(new[s["id"]].get("deferload")) == bool(s.get("deferload"))
        assert bool(new[s["id"]].get("nonvolatile")) == bool(s.get("nonvolatile"))


def test_instance_slot_first_and_flagged():
    first = library.manifests()["data.json"]["data"]["data_slots"][0]
    p = int(first["parameters"], 16)
    assert p & library.INSTANCE and p & library.OWN_FOLDER and "json" in first["extensions"]
    assert int(first["address"], 16) >> 28 not in (0x1, 0x2, 0x3)       # nobody in the core decodes it


def test_limits():
    ss = library.manifests()["data.json"]["data"]["data_slots"]
    assert len(ss) <= 32 and len({s["id"] for s in ss}) == len(ss)
    assert all(len(s["name"]) <= 15 for s in ss)


def test_tape_named_by_game_and_whole():
    t = slots()[3]
    p = int(t["parameters"], 16)
    assert t["nonvolatile"] and p & library.NV_NAME and p & library.NV_INIT
    assert int(t["size_maximum"], 16) == deploy.TAPE_BYTES and not t.get("secondary")


def test_instance_names_only_its_roles():
    j = library.instance("terminal-limit", {"cart": 0, "stream": 0})
    ds = j["instance"]["data_slots"]
    assert [d["id"] for d in ds] == [1, 5]
    assert ds[1]["filename"] == "terminal-limit/stream.bin"
    json.dumps(j)


def test_stage(tmp_path):
    core = tmp_path / "core" / f"Cores/{deploy.AUTHOR}.{deploy.CORENAME}"
    core.mkdir(parents=True)
    (core / "zeta.rbf_r").write_bytes(b"bits")
    (core / "core.json").write_text("{}")
    z, s = tmp_path / "a.zbin", tmp_path / "s.bin"
    z.write_bytes(b"z"), s.write_bytes(b"s")
    out = tmp_path / "out"
    library.stage(out, {"House A": ("house-a", {"cart": z, "stream": s}),
                        "House B": ("house-b", {"cart": z})}, tmp_path / "core")
    assert (out / library.COREDIR / "zeta.rbf_r").read_bytes() == b"bits"
    assert json.loads((out / library.COREDIR / "core.json").read_text())["core"]["metadata"]["shortname"] == "ZetaLib"
    assert (out / library.FILES_AT / "house-a/stream.bin").read_bytes() == b"s"
    assert not (out / library.FILES_AT / "house-b/stream.bin").exists()
    assert (out / library.SAVES / "House B.ztp").stat().st_size == deploy.TAPE_BYTES


def test_file_slots_like_the_arcade_cores():
    """the pattern seen working on his card: file slots parameters 0, not secondary"""
    for i in (1, 2, 4, 5, 6, 7):
        assert int(slots()[i]["parameters"], 16) == 0 and "secondary" not in slots()[i]


def test_flat_names():
    j = library.instance("tl-folded.", {"cart": 0, "stream": 0})
    assert [d["filename"] for d in j["instance"]["data_slots"]] == ["tl-folded.game.zbin", "tl-folded.stream.bin"]
