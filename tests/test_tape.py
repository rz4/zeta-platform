"""The tape: a session as its pad words (zeta/tape.py, docs/research/PLATFORM.md)."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zeta import asm, carts, deploy, spec, tape  # noqa: E402


def _session():
    """Something a thumb would do: holds, taps, chords, a long stand."""
    pads = [0] * 37 + [spec.PAD_START] + [0] * 5
    pads += [spec.PAD_UP] * 90 + [spec.PAD_UP | spec.PAD_X] * 3 + [spec.PAD_UP] * 12
    pads += [spec.PAD_X, 0, spec.PAD_X, 0, 0, spec.PAD_Y] + [0] * 400
    return pads


def test_a_tape_is_its_pads_and_nothing_else():
    """Encode, decode: the same pad word on every frame, and as many runs
    as there were changes."""
    pads = _session()
    head, back = tape.decode(tape.encode(pads, cart_sum_=0x1234))
    assert back == pads
    halves = len(tape._encode2(pads, None))
    assert head == {"build": spec.LOADER_BUILD, "cart_sum": 0x1234,
                    "runs": len(tape.runs(pads)), "form": 2, "seals": [],
                    "used": tape.HEADER_WORDS + (halves + 1) // 2}
    head1, back1 = tape.decode(tape.encode(pads, cart_sum_=0x1234, form=1))
    assert back1 == pads and head1["form"] == 1
    assert head1["used"] == tape.HEADER_WORDS + len(tape.runs(pads))
    assert head["runs"] < 20, "a tape of runs should be far shorter than its frames"


def test_the_recorders_memory_ends_the_tape():
    """The recorder's memory starts as zeros and the run being held is
    rewritten in place every frame -- so a tape cut ANYWHERE after a whole
    run is a whole tape, and trailing zeros are just the end."""
    pads = _session()
    for form in (1, 2):
        blob = tape.encode(pads, form=form)
        assert tape.decode(blob + bytes(4096))[1] == pads
    cut = tape.encode(pads, form=1)[:4 * (tape.HEADER_WORDS + 5)]   # five runs in
    assert tape.decode(cut)[1] == [p for n, p in tape.runs(pads)[:5] for _ in range(n)]
    # ZTP2 cut at every half: always a whole number of its runs
    blob = tape.encode(pads, seals=list(range(len(pads))))
    ends = [0]
    for n, _, _ in tape.runs2(pads):
        ends.append(ends[-1] + n)
    for k in range(2 * tape.HEADER_WORDS, len(blob) // 2 + 1):
        got = tape.decode(blob[:2 * k])[1]
        assert len(got) in ends and got == pads[:len(got)], k


def test_a_long_hold_is_more_than_one_run():
    """A run counts in sixteen bits; a pad held longer starts another."""
    pads = [spec.PAD_UP] * (tape.RUN_MAX + 10)
    r = tape.runs(pads)
    assert r == [(tape.RUN_MAX, spec.PAD_UP), (10, spec.PAD_UP)]
    assert tape.decode(tape.encode(pads, form=1))[1] == pads
    # ZTP2: a flip holds 2,047 frames, then the same pad goes on whole
    pads = [spec.PAD_UP] * (tape.FLIP_MAX + tape.WHOLE_MAX + 10)
    assert tape.runs2(pads) == [(tape.FLIP_MAX, (spec.PAD_UP, 0, 0, 0), True),
                                (tape.WHOLE_MAX, (spec.PAD_UP, 0, 0, 0), False),
                                (10, (spec.PAD_UP, 0, 0, 0), False)]
    assert tape.decode(tape.encode(pads))[1] == pads


def test_the_text_form_carries_the_same_session(tmp_path):
    pads = _session()
    tape.write_text(pads, tmp_path / "t.tape", note="a test")
    assert tape.read(tmp_path / "t.tape") == pads
    (tmp_path / "t.ztp").write_bytes(tape.encode(pads))
    assert tape.read(tmp_path / "t.ztp") == pads


def test_a_tape_knows_its_cart_and_its_machine(tmp_path):
    """The header's sum is every word of the cart as the loader sees them
    go by -- the .zbin's own words -- and a tape from another cart or
    another build says so."""
    cart = asm.assemble(carts.path("tear"))
    deploy.write_zbin(cart, tmp_path / "c.zbin")
    data = (tmp_path / "c.zbin").read_bytes()
    words = struct.unpack(f"<{len(data) // 4}I", data)
    assert tape.cart_sum(cart) == sum(words) & 0xFFFFFFFF
    head, _ = tape.decode(tape.encode([0, 1, 1], cart_sum_=tape.cart_sum(cart)))
    assert tape.check(head, cart) is None
    assert "cart" in tape.check(head, asm.assemble(carts.path("bounce")))
    old, _ = tape.decode(tape.encode([0], build=106))
    assert "build" in tape.check(old, cart)
    for b in tape.SAME_LAW:                     # only the recorder changed since
        same, _ = tape.decode(tape.encode([0], build=b, cart_sum_=tape.cart_sum(cart)))
        assert tape.check(same, cart) is None


def test_what_is_not_a_tape_is_refused():
    with pytest.raises(ValueError):
        tape.decode(b"\x00" * 64)
    with pytest.raises(ValueError):
        tape.decode(b"ZT")


# --------------------------------------------------------------------------
# the recorder (pocket/zeta_tape.v) against the reference encoder
# --------------------------------------------------------------------------
import shutil       # noqa: E402
import subprocess   # noqa: E402

needs_verilator = pytest.mark.skipif(shutil.which("verilator") is None,
                                     reason="verilator not installed")


def _record(script: str) -> tuple[list[int], dict]:
    from zeta import silicon
    r = subprocess.run([str(silicon.tape_sim())], input=script,
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-400:]
    words = [int(l, 16) for l in r.stdout.split("\n") if len(l) == 8]
    q = [l.split() for l in r.stdout.split("\n") if l.startswith("Q ")]
    stats = {q[-1][i]: int(q[-1][i + 1]) for i in range(1, len(q[-1]), 2)} if q else {}
    return words, stats


def _cart_script(cart) -> str:
    """The loader's delivery: every word of the cart, then the signature
    it writes about itself (which the sum must NOT include)."""
    out = [f"B 0 {a:x} {w:x}" for a, w in enumerate(cart["imem"])]
    out += [f"B 1 {int(a):x} {v & spec.WORD_MASK:x}" for a, v in cart.get("dmem", {}).items()]
    out += [f"B 2 {int(a):x} {v & spec.WORD_MASK:x}" for a, v in cart.get("cram", {}).items()]
    out += [f"B 1 {spec.LOADER_SIG + i:x} {0xC0FFEE00 + i:x}" for i in range(6)]
    out += [f"B 1 {spec.LOADER_SIG2 + i:x} {0xC0FFEE00 + i:x}" for i in range(6)]
    return "\n".join(out) + "\n"


from zeta import silicon  # noqa: E402
METERED = "F38_METER" in silicon.switches()


def _halves(words) -> list[int]:
    return [h for w in words for h in (w & 0xFFFF, w >> 16)]


def _is_reference(words, pads, seals, cart_sum_=0):
    """The silicon's words ARE encode()'s image up to the half that ends
    the tape, and that half is zero -- in a memory that powered up dirty
    (the half after it, in the same word, may be anything)."""
    end = 2 * tape.HEADER_WORDS + len(tape._encode2(pads, seals))
    want = _halves(struct.unpack(f"<{(end + 1) // 2}I",
                                 tape.encode(pads, cart_sum_, seals=seals)[:4 * ((end + 1) // 2)]))
    got = _halves(words)
    assert len(got) > end, "read too little"
    if METERED:
        want[6] |= 2                    # the header says so (frontier 38), and nothing else differs
    assert got[:end] == want[:end]
    assert got[end] == 0, "the tape does not end where the session did"


@needs_verilator
def test_the_recorder_writes_the_reference_tape():
    """The silicon's image IS encode()'s, word for word: the header (with
    the cart's sum, the loader's own signature left out), every run, and
    the zero that ends it -- in an SRAM that powered up dirty."""
    cart = asm.assemble(carts.path("tear"))
    pads = _session()
    script = _cart_script(cart) + "R\n" + "".join(f"P {p:x}\n" for p in pads)
    want = tape.encode(pads, tape.cart_sum(cart), seals=[0] * len(pads))
    n = len(want) // 4 + 1
    words, stats = _record(script + f"D {n}\nQ\n")
    _is_reference(words, pads, [0] * len(pads), tape.cart_sum(cart))
    head, back = tape.decode(struct.pack(f"<{n}I", *words))
    assert back == pads and tape.check(head, cart) is None
    # the SRAM is unmeasured on glass: the recorder must stay slow with it
    assert stats["min_pulse"] >= 2 and stats["min_hold"] >= 1, stats


@needs_verilator
def test_the_tape_is_whole_at_every_instant():
    """Read back after EVERY frame of a busy stretch: each time, the tape
    decodes to exactly the session so far. There is no finish step."""
    pads = [0, 0, 16, 16, 0, 64, 64, 64, 80, 0, 0, 1, 1, 1, 1, 0]
    script, upto = "R\n", []
    for i, p in enumerate(pads):
        n = len(tape.encode(pads[:i + 1], seals=[0] * (i + 1))) // 4 + 1
        script += f"P {p:x}\nD {n}\n"
        upto.append(n)
    words, _ = _record(script)
    at = 0
    for i, n in enumerate(upto):
        chunk = words[at:at + n]
        at += n
        assert tape.decode(struct.pack(f"<{n}I", *chunk))[1] == pads[:i + 1], \
            f"after frame {i} the tape read {chunk}"


@needs_verilator
def test_a_frame_pressed_against_the_last_is_not_lost():
    """Two latches three clocks apart -- far closer than frames ever are
    -- while the recorder is mid-access: both are on the tape."""
    pads = [1, 2, 2, 4]
    script = "R\n" + f"P {pads[0]:x} 3\nP {pads[1]:x} 300\nP {pads[2]:x} 3\nP {pads[3]:x} 300\nD 11\n"
    words, _ = _record(script)
    assert tape.decode(struct.pack("<11I", *words))[1] == pads


def _fits(pads, seals=True) -> int:
    """How many of these frames a full ZTP2 tape holds (they all differ)."""
    lo, hi = 0, len(pads)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        try:
            tape.encode(pads[:mid], seals=[0] * mid if seals else None)
            lo = mid
        except ValueError:
            hi = mid - 1
    return lo


@needs_verilator
def test_the_recorder_holds_three_times_what_build_114s_did():
    """His sessions of 2026-12-08 both filled ZTP1 at 16,381 runs, 93% of
    them one button flipped. A new run every frame, each one button
    flipped, past where ZTP1 ended and on to where ZTP2 does: the image is
    the session's first runs and nothing after them, still whole, still
    ended -- and at least twice as many as before."""
    pads = [i & 1 for i in range(1, 52000)]
    runs = _fits(pads)
    assert runs > 3 * 16381, runs
    script = "R\n" + "".join(f"P {p:x} 60\n" for p in pads) + f"D {tape.WORDS}\n"
    words, _ = _record(script)
    assert len(words) == tape.WORDS
    head, back = tape.decode(struct.pack(f"<{tape.WORDS}I", *words))
    assert back == pads[:runs], (len(back), runs)
    assert len(head["seals"]) == -(-runs // tape.SEAL_EVERY)


@pytest.mark.skipif(METERED, reason="a metered tape ends sooner: its times grow down from the top (frontier 38)")
@needs_verilator
def test_a_tape_of_whole_runs_fills_and_stops_whole():
    """The worst case: every run two buttons from the last (a whole run,
    two halves and a seal an eighth): it still ends whole at the top."""
    pads = [(3, 12)[i & 1] for i in range(30000)]
    runs = _fits(pads)
    assert 16381 < runs < 30000
    script = "R\n" + "".join(f"P {p:x} 60\n" for p in pads) + f"D {tape.WORDS}\n"
    words, _ = _record(script)
    head, back = tape.decode(struct.pack(f"<{tape.WORDS}I", *words))
    assert back == pads[:runs], (len(back), runs)


@needs_verilator
def test_a_tape_being_collected_stops_growing():
    """Once the OS starts reading the tape out, nothing more is recorded:
    each word is fetched a read ahead of the bridge, and a tape still
    growing would be read with a frame missing from its middle."""
    pads = [1, 1, 2]
    script = "R\n" + "".join(f"P {p:x}\n" for p in pads) + "F\nP 4\nP 4\nP 8\nD 9\n"
    words, _ = _record(script)
    assert tape.decode(struct.pack("<9I", *words))[1] == pads


# ---- four pads (frontier 38): ZTP1 ----------------------------------------
def _quartet():
    """A session with company: alone, then pad 2 joins, then all four,
    then alone again -- and a frame where only the fourth speaks."""
    s = [(1, 0, 0, 0)] * 3 + [(1, 16, 0, 0)] * 2 + [(0, 16, 0, 0)]
    s += [(4, 8, 2, 1)] * 5 + [(4, 8, 3, 1)] * 2      # (only the third moved)
    s += [(4, 8, 2, 0x801)] + [(0, 0, 0, 32)] * 2
    s += [(0, 0, 0, 0)] * 4 + [(16, 0, 0, 0)]
    return s


def test_four_pads_cost_nothing_until_someone_joins():
    alone = _session()
    assert len(tape.encode(alone, form=1)) == len(tape.encode(alone, form=0))
    q = _quartet()
    head, back = tape.decode4(tape.encode(q))
    assert back == q and head["form"] == 2
    head, back = tape.decode4(tape.encode(q, form=1))
    assert back == q and head["form"] == 1
    assert tape.decode(tape.encode(q))[1] == [p[0] for p in q]
    words = struct.unpack(f"<{len(tape.encode(q, form=1)) // 4}I", tape.encode(q, form=1))
    lone = [w for w in words[tape.HEADER_WORDS:] if not w & tape.MORE]
    assert words[tape.HEADER_WORDS] == (3 << 16) | 1        # one word, as ever
    assert len(lone) > 2


def test_ztp2_is_these_halves():
    """ZTP2 pinned by hand (frontier 45), so that neither encode() nor the
    recorder that is checked against it can drift together: a whole run
    with its seal, flips of bits 4, 6, 4, a two-button change, company,
    and the ninth run sealed again."""
    q = [(0, 0, 0, 0)] * 2 + [(16, 0, 0, 0)] * 3 + [(80, 0, 0, 0)] + [(64, 0, 0, 0)] * 2
    q += [(3, 0, 0, 0)] + [(3, 2, 0, 0)] * 2
    q += [(p, 0, 0, 0) for p in (2, 0, 1, 0, 8, 0, 1)]
    blob = tape.encode(q, 0xABCD, build=115, seals=[0x1000 + i for i in range(len(q))])
    assert list(struct.unpack(f"<{len(blob) // 2}H", blob)) == [
        0x5032, 0x5A54, 115, 0, 0xABCD, 0, 1, 8,       # 'ZTP2', build, sum, sealed every 8
        0x0002, 0x0000, 0x1001, 0x0000,                # whole: 2 frames of nobody; seal (frame 1)
        0xA003, 0xB001, 0xA002,                        # flip bit 4 x3, bit 6 x1, bit 4 x2
        0x0001, 0x0003,                                # whole: 3 (two buttons at once)
        0x4002, 0x0003, 0x0002, 0x0000, 0x0000,        # company: pad 2 holds 2
        0x8001, 0x8801,                                # flip bit 0, bit 1
        0x8001, 0x100D, 0x0000,                        # the ninth run: flip bit 0, sealed (frame 13)
        0x8001, 0x9801, 0x9801, 0x8001,
        0x0000]                                        # the end
    head, back = tape.decode4(blob)
    assert back == q and head["seals"] == [(1, 0x1001), (13, 0x100D)] and head["runs"] == 13


def test_the_old_tape_is_still_read():
    pads = _session() + [spec.PAD_UP] * 40000               # a run past 32,767
    old = tape.encode(pads, cart_sum_=7, form=0)
    head, back = tape.decode(old)
    assert back == pads and head["form"] == 0 and head["cart_sum"] == 7
    assert tape.decode4(old)[1] == [(p, 0, 0, 0) for p in pads]
    assert tape.decode(tape.encode(pads))[1] == pads        # ...and split at 32,767 now
    with pytest.raises(ValueError):
        tape.encode(_quartet(), form=0)


def test_a_tape_cut_inside_a_run_ends_before_it():
    q = [(1, 0, 0, 0)] * 2 + [(1, 2, 3, 4)] * 3
    for form in (1, 2):
        blob = tape.encode(q, form=form)
        assert tape.decode4(blob[:-4])[1] == q[:2]
        assert tape.decode4(blob[:-8])[1] == q[:2]


def test_the_text_tape_carries_four(tmp_path):
    q = _quartet()
    tape.write_text(q, tmp_path / "q.tape")
    assert tape.read4(tmp_path / "q.tape") == q
    assert tape.read(tmp_path / "q.tape") == [p[0] for p in q]
    (tmp_path / "q.ztp").write_bytes(tape.encode(q))
    assert tape.read4(tmp_path / "q.ztp") == q


def test_a_tape_of_four_replays_the_session():
    """quartet.zol driven by four pads, then again from its tape: the
    same machine to the last word and the last pixel -- and NOT the same
    as the first pad's words alone."""
    import numpy as np
    from zeta import cabinet
    cart = cabinet.load_cart(carts.path("quartet"))
    pads = [cabinet.wiggle(f, 4) for f in range(40)]
    live = cabinet.VirtualMachine(cart)
    for p in pads:
        live.frame(*p)
    back = tape.replay(cart, tape.decode4(tape.encode(pads, tape.cart_sum(cart)))[1])
    assert list(back.vm.dmem) == list(live.vm.dmem)
    assert np.array_equal(back.framebuffer(), live.framebuffer())
    solo = tape.replay(cart, [p[0] for p in pads])
    assert list(solo.vm.dmem) != list(live.vm.dmem)


@pytest.mark.parametrize("form", [1, 2])
def test_a_sealed_tape_names_where_a_session_parted(form):
    """A seal a run (ZTP1) or an eighth run (ZTP2): the same cart and pads
    reach every one. One bit of one pad at one frame, on any pad, and the
    first sealed run to end after it says so -- with every run before it
    still proven."""
    from zeta import cabinet
    cart = cabinet.load_cart(carts.path("quartet"))
    pads = [cabinet.wiggle(f, 4) for f in range(40)] + [(f & 3, 0, 0, 0) for f in range(60)]
    live = tape.replay(cart, pads)
    blob = tape.encode(pads, tape.cart_sum(cart), seals=live.frame_seals, form=form)
    head, back = tape.decode4(blob)
    every = 1 if form == 1 else tape.SEAL_EVERY
    assert back == pads and len(head["seals"]) == -(-head["runs"] // every) > 10
    assert all(live.frame_seals[f] == s for f, s in head["seals"])
    assert tape.sealed(head, tape.replay(cart, back)) is None
    for k in range(4):
        other = [list(p) for p in back]
        other[17 if form == 1 else 47][k] ^= 0x40   # a button nothing reads
        why = tape.sealed(head, tape.replay(cart, other))
        ends = [f for f, _ in head["seals"]]
        at = 17 if form == 1 else 47
        first_after = min(f for f in ends if f > at)
        last_before = max([f for f in ends if f <= at], default=-1)
        assert why and f"up to frame {last_before + 1} " in why \
            and f"by frame {first_after + 1}:" in why, (k, why)
    assert tape.sealed(head, tape.replay(cabinet.load_cart(carts.path("sealed")), back))
    # a tape that kept no seals says nothing, and costs what it did
    bare = tape.encode(pads, form=form)
    assert tape.decode(bare)[0]["seals"] == [] and len(bare) < len(blob)
    assert tape.sealed(tape.decode(bare)[0], live) is None
    assert tape.sealed(tape.decode(tape.encode([1, 2], form=0))[0], live) is None
    # ...and a sealed tape cut inside a run ends before it
    assert tape.decode4(blob[:-4])[1] == pads[:len(tape.decode4(blob[:-4])[1])]
    assert len(tape.decode4(blob[:-4])[1]) < len(pads)


def _xscript(q):
    return "".join(f"X {b:x} {c:x} {d:x}\nP {a:x}\n" for a, b, c, d in q)


@needs_verilator
def test_the_recorder_writes_four_pads_as_the_reference_does():
    q = _quartet()
    want = tape.encode(q, seals=[0] * len(q))
    n = len(want) // 4 + 1
    words, stats = _record("R\n" + _xscript(q) + f"D {n}\nQ\n")
    _is_reference(words, q, [0] * len(q))
    assert stats["min_pulse"] >= 2 and stats["min_hold"] >= 1, stats


@needs_verilator
def test_the_recorder_seals_every_eighth_run():
    """Runs 0, 8, 16 ... end with the seal handed over with their LATEST
    frame's pads -- whether that frame began the run or lengthened it --
    and the tape is encode()'s, and ends in a zero, after every frame:
    flips, whole runs, company, sealed and not. After the collection has
    begun nothing moves."""
    q = [(1, 0, 0, 0), (1, 0, 0, 0), (2, 3, 0, 0), (2, 3, 0, 0), (2, 3, 0, 0),
         (0, 0, 0, 0), (0, 0, 5, 0)]
    q += [(p, 0, 0, 0) for p in (0, 4, 4, 6, 7, 0x8007, 0x8007, 0x8006, 0x10, 0x10, 0x10,
                                 0x30, 0x30, 0x20, 0, 0, 1, 3)]
    q += [(1, 0, 0, 2), (1, 0, 0, 2), (0, 0, 0, 0)]
    seals = [(0x9E3779B9 * (i + 1)) & 0xFFFFFFFF for i in range(len(q))]
    script, upto = "R\n", []
    for i, (p, s) in enumerate(zip(q, seals)):
        n = len(tape.encode(q[:i + 1], seals=seals[:i + 1])) // 4 + 1
        script += f"S {s:x}\n" + _xscript([p]) + f"D {n}\n"
        upto.append(n)
    script += "F\nS deadbeef\nP 9\n" + f"D {upto[-1]}\n"
    words, _ = _record(script)
    at = 0
    for i, n in enumerate(upto + [upto[-1]]):
        chunk = words[at:at + n]
        at += n
        j = min(i, len(q) - 1)
        _is_reference(chunk, q[:j + 1], seals[:j + 1])
    head, back = tape.decode4(struct.pack(f"<{upto[-1]}I", *words[-upto[-1]:]))
    rs = tape.runs2(q)
    assert back == q and len(rs) > 2 * tape.SEAL_EVERY
    assert any(fl for _, _, fl in rs) and any(not fl for _, _, fl in rs)
    ends = [sum(n for n, _, _ in rs[:r + 1]) - 1 for r in range(0, len(rs), tape.SEAL_EVERY)]
    assert head["seals"] == [(f, seals[f]) for f in ends]


@needs_verilator
def test_the_tape_of_four_is_whole_at_every_instant():
    q = _quartet()
    script, upto = "R\n", []
    for i in range(len(q)):
        n = len(tape.encode(q[:i + 1], seals=[0] * (i + 1))) // 4 + 1
        script += _xscript(q[i:i + 1]) + f"D {n}\n"
        upto.append(n)
    words, _ = _record(script)
    at = 0
    for i, n in enumerate(upto):
        chunk = words[at:at + n]
        at += n
        assert tape.decode4(struct.pack(f"<{n}I", *chunk))[1] == q[:i + 1], \
            f"after frame {i} the tape read {chunk}"
        # the zero that ends it, in a memory that powered up dirty: a run
        # of five halves has its zero five halves on, not one
        _is_reference(chunk, q[:i + 1], [0] * (i + 1))


def test_the_tape_comes_home_from_the_card(tmp_path, capsys):
    """zeta sd tape: the file the OS wrote, trimmed to the session, named
    by when it was written, and checked against the cart it claims."""
    from zeta import sdcard
    cart = asm.assemble(carts.path("tear"))
    pads = _session()
    card = tmp_path / "card"
    f = card / deploy.TAPE_FILE
    f.parent.mkdir(parents=True)
    f.write_bytes(tape.encode(pads, tape.cart_sum(cart)).ljust(deploy.TAPE_BYTES, b"\0"))
    got = sdcard.tape(card, tmp_path / "tapes", cart)
    assert got is not None and tape.read(got) == pads
    assert got.stat().st_size < 200, "the blank after the session came home too"
    assert "matches the cart" in capsys.readouterr().out
    f.write_bytes(bytes(deploy.TAPE_BYTES))                 # a blank tape
    assert sdcard.tape(card, tmp_path / "tapes") is None


def test_a_tape_the_pocket_rotated_comes_home_straight(tmp_path, capsys):
    """Build 106 on glass: the file is the recorder's image rotated by one
    word, the magic last. The pull undoes it; a straight image is left
    alone; and what is neither is still refused."""
    from zeta import sdcard
    pads = _session()
    image = tape.encode(pads, 0x1234).ljust(deploy.TAPE_BYTES, b"\0")
    rotated = image[4:] + image[:4]
    assert tape.from_card(rotated) == image and tape.from_card(image) == image
    card = tmp_path / "card"
    f = card / deploy.TAPE_FILE
    f.parent.mkdir(parents=True)
    f.write_bytes(rotated)
    got = sdcard.tape(card, tmp_path / "tapes")
    assert got is not None and tape.read(got) == pads
    junk = bytes(range(256)) * (deploy.TAPE_BYTES // 256)
    assert tape.from_card(junk) == junk


def test_the_manifest_declares_the_tape_and_staging_lays_it(tmp_path):
    slots = deploy.manifests()["data.json"]["data"]["data_slots"]
    t = [s for s in slots if s["name"] == "Tape"][0]
    assert t["nonvolatile"] is True and t["address"] == "0x30000000"
    assert int(t["size_maximum"], 16) == deploy.TAPE_BYTES == 4 * tape.WORDS
    assert deploy.manifests(menu=True)["data.json"]["data"]["data_slots"][-1] == t
    deploy.stage_tape(tmp_path)
    assert (tmp_path / deploy.TAPE_FILE).read_bytes() == bytes(deploy.TAPE_BYTES)


# --------------------------------------------------------------------------
# the loop's desktop half: the game off the card, the save it started
# with, the session again
# --------------------------------------------------------------------------
def _a_pocket(tmp_path, start, pads):
    """A card as the Pocket leaves it: the `save` probe staged as a game,
    played from a save reading `start`, its tape and its save written."""
    from zeta import cabinet
    card = tmp_path / "card"
    core = tmp_path / "core"
    cdir = core / f"Cores/{deploy.AUTHOR}.{deploy.CORENAME}"
    cdir.mkdir(parents=True)
    (cdir / "zeta.rbf_r").write_bytes(b"bitstream")
    (core / "Platforms").mkdir()
    deploy.stage_menu(card, {"SAVE": carts.path("save")}, core, film=False)
    game = card / deploy.ASSETS / "SAVE.zbin"
    (card / deploy.ASSETS / "card.bin").write_bytes(struct.pack("<I", start))
    return card, game


def _play(card, game, pads):
    cart = deploy.read_zbin(game, card / deploy.ASSETS)
    m = tape.replay(cart, pads)
    (card / deploy.TAPE_FILE).write_bytes(
        tape.encode(pads, tape.cart_sum(cart)).ljust(deploy.TAPE_BYTES, b"\0"))
    (card / deploy.ASSETS / "card.bin").write_bytes(
        struct.pack(f"<{len(m.vm.sd[2])}I", *m.vm.sd[2]))
    return m


def test_the_game_on_the_card_is_the_cart_that_was_staged(tmp_path):
    """read_zbin undoes write_zbin: same sum (so the tape names it), same
    machine frame for frame."""
    import numpy as np
    from zeta import cabinet, sdcard
    cart = asm.assemble(carts.path("tear"))
    z = tmp_path / "tear.zbin"
    deploy.write_zbin(cart, z)
    back = deploy.read_zbin(z)
    assert tape.cart_sum(back) == tape.cart_sum(cart) == sdcard.zbin_sum(z)
    a, b = cabinet.VirtualMachine(cart), cabinet.VirtualMachine(back)
    for f, p in enumerate(_session()[:40]):
        a.frame(p)
        b.frame(p)
        assert np.array_equal(a.framebuffer(), b.framebuffer()), f"frame {f}"
        assert np.array_equal(a.audio(), b.audio())
    assert a.vm.dmem == b.vm.dmem


def test_every_visit_keeps_the_save_and_a_push_keeps_the_tape(tmp_path):
    """A replay needs the save its session STARTED with, so each visit to
    the card copies the save home (once per change). And a push must not
    blank a tape nobody has brought home, though the staged blank is the
    newer file."""
    import os
    import time
    from zeta import sdcard
    card, game = _a_pocket(tmp_path, 5, [])
    home = tmp_path / "home"
    first = sdcard.saves_home(card, home, "20261120-100000")
    assert [f.name for f in first] == ["20261120-100000.card.bin"]
    assert sdcard.saves_home(card, home, "20261120-110000") == first      # unchanged
    _play(card, game, [0] * 150)
    assert len(list(home.glob("*.card.bin"))) == 1
    second = sdcard.saves_home(card, home, "20261120-120000")
    assert second != first and second[0].read_bytes() == struct.pack("<I", 6)

    recorded = (card / deploy.TAPE_FILE).read_bytes()
    staged = tmp_path / "staged"
    deploy.stage_tape(staged)
    later = time.time() + 3600
    os.utime(staged / deploy.TAPE_FILE, (later, later))
    sdcard.TAPES, keep = home, sdcard.TAPES
    try:
        sdcard.push(card, staged)
    finally:
        sdcard.TAPES = keep
    assert (card / deploy.TAPE_FILE).read_bytes() == recorded
    assert sdcard.TAPE_NAME == Path(deploy.TAPE_FILE).name
    # ...and the push's own copy of the save went where it was told, not
    # into the real build/tapes (a default argument bound at import did
    # exactly that once, and left a test's save among the real ones)
    assert len(list(home.glob("*.card.bin"))) == 2


def test_the_session_again_writes_the_save_the_pocket_wrote(tmp_path, capsys):
    """THE LOOP, on the desktop: a visit keeps the save; the game is
    played; the tape comes home and names its game off the card; and the
    replay -- that game's bytes, the save it started with, the pads --
    leaves the save the Pocket was left with. From the wrong starting
    save it does not, and says so."""
    from zeta import cli, sdcard
    pads = [0] * 90 + [1] * 30 + [0] * 60
    card, game = _a_pocket(tmp_path, 5, pads)
    home = tmp_path / "home"
    start = sdcard.saves_home(card, home, "20261120-100000")[0]
    _play(card, game, pads)
    got = sdcard.tape(card, home)
    out = capsys.readouterr().out
    assert "the game: SAVE.zbin" in out and f"--card {start}" in out
    end = sorted(home.glob("*.card.bin"))[-1]
    assert end != start and f"--expect {end}" in out
    assert cli.main(["replay", str(got), str(game), "--card", str(start),
                     "--expect", str(end)]) == 0
    assert "REPLAY PASS" in capsys.readouterr().out
    wrong = tmp_path / "card.bin"
    wrong.write_bytes(struct.pack("<I", 9))
    assert cli.main(["replay", str(got), str(game), "--card", str(wrong),
                     "--expect", str(end)]) == 1
    assert "REPLAY FAIL" in capsys.readouterr().out
    # ...and a tape is refused against a game it was not recorded on
    other = tmp_path / "tear.zbin"
    deploy.write_zbin(asm.assemble(carts.path("tear")), other)
    assert cli.main(["replay", str(got), str(other)]) == 1


def test_a_sealed_tape_whose_magic_lost_its_low_bit_is_read_as_what_it_is():
    """On glass (2026-11-30) every sealed tape came back rotated a word and with 'ZTP0' where the recorder wrote
    'ZTP1'. from_card puts both right; a true ZTP0 (word 3 clear) passes untouched."""
    import struct
    pads = _session()
    img = tape.encode(pads, cart_sum_=7, seals=list(range(len(pads))), form=1)
    img += bytes(4 * tape.WORDS - len(img))
    bad = struct.pack("<I", tape.MAGIC0) + img[4:]
    card = bad[4:] + bad[:4]                                   # rotated a word: the magic is the file's last
    head, back = tape.decode4(tape.from_card(card))
    assert [p[0] for p in back] == pads and head["form"] == 1 and len(head["seals"]) == head["runs"]
    assert head["used"] == tape.HEADER_WORDS + 2 * head["runs"]
    old = tape.encode(pads, cart_sum_=7, form=0)
    assert tape.from_card(old) == old


@needs_verilator
@pytest.mark.skipif(not METERED, reason="the clock meter is a switch (silicon/switches.txt)")
@pytest.mark.parametrize("gap", [2, 3, 6, 12, 20, 80, 2000])
def test_the_meter_never_costs_a_pad(gap):
    """A frame that ends inside the vblank is followed by the next frame's pad three clocks later (measured on the
    video head). As sent, the meter refused that pad while its own write was pending: half of these were lost."""
    n = 40
    sim = silicon.tape_sim()
    script = "R\n" + "".join(f"P {0x10 + i:x} {3000 + 7 * i}\nM {gap}\n" for i in range(n)) + "D 32768\n"
    r = subprocess.run([str(sim)], input=script, capture_output=True, text=True)
    words = [int(l, 16) for l in r.stdout.split("\n") if len(l) == 8]
    blob = struct.pack(f"<{len(words)}I", *words)
    _, pads = tape.decode4(blob)
    assert [p[0] for p in pads] == [0x10 + i for i in range(n)]
    h = _halves(words)
    assert h[-1] == n
    clocks = [(h[-2 - 2 * j] & 15) << 16 | h[-3 - 2 * j] for j in range(n)]
    assert all(h[-2 - 2 * j] >> 4 == 0xC38 for j in range(n))
    assert clocks == [3002 + 7 * i for i in range(n)], clocks[:4]
