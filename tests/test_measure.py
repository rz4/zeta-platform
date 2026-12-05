"""zeta/measure.py on a cart that is not TND: the instruments read a forged cart's names and nothing of a game."""
from zeta import measure, spec
from zeta.forge import Cart, Table


def _cart(path, *, pad_first=0, step=1, bug_at=None):
    """a counter moved by the pad, a table it reads by index, and a pointer into that table.
    pad_first: words placed before everything (the layout moved). bug_at: a frame count at which it adds one more."""
    cart = Cart("measured")
    p = cart.program()
    if pad_first:
        cart.var("moved", pad_first)
    tab = cart.data(Table([3, 1, 4, 1, 5, 9, 2, 6]), "steps")
    cart.data(Table([7] * 6), "never")
    count, at, got = cart.var("count"), cart.var("at"), cart.var("got")
    top = p.label("frame")
    p.mark(top)
    p.load(spec.REG_PAD).push(1).emit("and", f"jz {top}_idle")
    p.load(count).push(step).emit("add").store(count)
    p.mark(f"{top}_idle")
    p.load(count).push(7).emit("and").push(int(tab)).emit("add").store(at)        # (a POINTER: it moves with the layout)
    p.load(at).emit("loadi").store(got)
    if bug_at is not None:
        p.load(spec.REG_FRAME).push(bug_at).emit("eq", f"jz {top}_ok")
        p.load(count).push(1).emit("add").store(count)
        p.mark(f"{top}_ok")
    p.emit("halt")
    cart.write(path)
    return path


TAPE = [(f // 3) & 1 for f in range(240)]                # (held three frames, let go three)


def test_a_moved_layout_is_the_same_game_and_its_pointer_is_told_apart(tmp_path):
    a, b = _cart(tmp_path / "a.zol"), _cart(tmp_path / "b.zol", pad_first=37)
    assert measure.names(a)["steps"][0] + 37 == measure.names(b)["steps"][0]
    r = measure.same(a, b, TAPE)
    assert r["frames"] == 240 and r["cells"] >= 3 and not r["different"], r
    assert ("at", 0) in r["pointers"]
    assert measure.pictures(a, b, TAPE, 40)["differ"] == 0


def test_a_change_in_what_the_game_does_is_found_at_its_frame(tmp_path):
    a, b = _cart(tmp_path / "a.zol"), _cart(tmp_path / "b.zol", pad_first=37, bug_at=100)
    r = measure.same(a, b, TAPE)
    assert ("count", 0) in r["different"] and r["different"]["count", 0][0] == 100, r
    assert measure.same(a, b, TAPE, frames=90)["different"] == {}          # (a tape proves what it exercises)
    assert ("count", 0) not in measure.same(a, b, TAPE, skip=["count", "got", "at"])["different"]


def test_a_hold_keeps_frames_of_moved_state_out(tmp_path):
    a, b = _cart(tmp_path / "a.zol"), _cart(tmp_path / "b.zol", bug_at=100)
    assert measure.same(a, b, TAPE, holds=["count>0"])["different"] == {}  # (held from the first press on)
    assert measure.hold("mode=1,2")[1](2) and not measure.hold("mode=1,2")[1](3)


def test_reads_names_the_table_no_frame_read(tmp_path):
    a = _cart(tmp_path / "a.zol")
    seen = measure.reads(a, TAPE)
    rows = {n: (k, miss) for n, k, miss in measure.unread(a, seen)}
    assert rows["never"] == (6, 6)
    assert "steps" not in rows                                              # (every row of it was read by index)
    late = {n: miss for n, k, miss in measure.unread(a, measure.reads(a, TAPE, after=239))}
    assert late["steps"] == 7                                               # (one frame reads one row)


def test_the_senses_paint_leaves_every_word_as_a_full_paint():
    """gpu.SENSE_ONLY (replays of carts whose play reads the glass): on every witness cart -- the glass's answers
    (VIS, WHERE ON THE GLASS, the gaze, the pick, the plate's shade) and everything they are made over (textures,
    blends, plates, outlines, fog, the long list) -- every word of DMEM, every frame, as a full paint's. And it is
    not a blind paint: on `where` the answers are there"""
    from pathlib import Path
    from zeta import cabinet, gpu
    carts = sorted(Path(__file__).resolve().parents[1].glob("carts/witness/*.zol"))
    assert len(carts) > 40
    pads = [(1 << (f // 7 % 12)) if f % 3 else 0 for f in range(90)]
    for z in carts:
        a, b = cabinet.VirtualMachine(cabinet.load_cart(z)), cabinet.VirtualMachine(cabinet.load_cart(z))
        try:
            for f, p in enumerate(pads):
                gpu.SENSE_ONLY = False
                try:
                    a.frame(p)
                except Exception:
                    break                       # (a cart these pads stop, painted fully too: not a comparison)
                gpu.SENSE_ONLY = True
                b.frame(p)
                assert a.vm.dmem == b.vm.dmem, (z.name, f, [i for i in range(len(a.vm.dmem)) if a.vm.dmem[i] != b.vm.dmem[i]][:6])
        finally:
            gpu.SENSE_ONLY = False
        if z.name == "where.zol":
            assert any(b.vm.dmem[spec.PERC_BASE + 2 * k] != spec.PERC_UNSEEN for k in range(spec.OL_MAX))
