"""TND ASCENSION S1, E1: the record's second page from the card, and the sound events the palace had lost.
The record is third-party and local: without its bakes these do not run."""
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from zeta import cabinet, gpu, spec

ROOT = Path(__file__).resolve().parents[3]
BAKES = [ROOT / "assets" / "tnd" / n for n in ("song.npz", "song_hq.npz", "title_film.npz")]
pytestmark = pytest.mark.skipif(not all(b.is_file() for b in BAKES), reason="the record's bakes are local")


@pytest.fixture(scope="module")
def song(tmp_path_factory):
    out = tmp_path_factory.mktemp("song") / "tnd-song.zol"
    env = {k: v for k, v in os.environ.items() if k not in ("TND_AT", "TND_STANDS", "TND_NEON", "TND_SIGIL")}
    env.update(TND_SONG="1", TND_LAYER="15", TND_OUT=str(out))
    subprocess.run([sys.executable, str(ROOT / "games" / "tnd" / "gen_tnd.py")], env=env, check=True, capture_output=True)
    return out


def _machine(z, whole_file=True):
    cart = cabinet.load_cart(z)
    if whole_file:
        cart["sd"][7] = [int(w) for w in np.fromfile(z.parent / "tnd-music.bin", dtype="<u4")]
    sym = {m.group(1): int(m.group(3)) for m in re.finditer(r"^; (\w+): (\d+) words at (\d+)", z.read_text(), re.M)}
    return cabinet.VirtualMachine(cart), sym


def _bake():
    argv, sys.argv = sys.argv, ["tnd_song_hq"]
    try:
        sp = importlib.util.spec_from_file_location("tnd_song_hq", ROOT / "games" / "tnd" / "tools" / "tnd_song_hq.py")
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
    finally:
        sys.argv = argv
    return m


def test_the_mixer_sums_exactly_what_the_bake_solved_for(song, monkeypatch):
    """every frame in which only the record's voices sound, all 800 samples are the bake's own model of them: five
    voices on the cart's page, two on the card's half a sample later (or, the card's not there, all seven on the
    cart's) -- which needs E1's events, the walk's second increment, at their samples"""
    monkeypatch.setattr(gpu, "render", lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8))
    hq = _bake()
    m, sym = _machine(song)
    d, wb = m.vm.dmem, sym["wave_pages"]

    def page(a):
        w = np.array(d[a:a + 64], np.uint32)
        b = np.stack([(w >> (8 * k)) & 255 for k in range(4)], 1).reshape(-1).astype(np.int64)
        return np.where(b > 127, b - 256, b)
    quiet = on = wrong = 0
    for f in range(700):
        m.frame(0)
        if f < 300:
            continue
        assert d[spec.AU_EV_BASE] >= 9, "the sound events are not listed (E1)"
        on += d[sym["music_on"]]
        n = d[spec.AU_EV_BASE]
        if any(d[spec.AU_BASE + 2 * c + 1] & 15 for c in (0, 1, 2, 3, 11, 12, 13, 14, 15)) or any(
                ((d[spec.AU_EV_BASE + 1 + 2 * e] >> spec.AU_EV_CH_SHIFT) & 15) not in range(4, 11) for e in range(n)):
            continue
        quiet += 1
        want = np.zeros(800, np.int64)                           # each voice: its level x 8 x its page, by its walk
        for c in range(4, 11):                                   # (the bank's page 1 is the cart's; 3 on, the card's,
            ctrl = d[spec.AU_BASE + 2 * c + 1]                   #  each walked by its own held-back voices)
            pg = (ctrl >> 8) & 7
            assert pg == 1 or (d[sym["music_on"]] and 3 <= pg < 2 + hq.PAGES), (c, pg)
            want += (ctrl & 15) * 8 * page(wb + 64 * pg)[hq.MAPS[0 if pg == 1 else pg - 2]]
        if d[sym["music_on"]]:
            assert sorted({(d[spec.AU_BASE + 2 * c + 1] >> 8) & 7 for c in range(4, 11)}) == [1] + list(range(3, 2 + hq.PAGES))
        want >>= 2
        levels = [d[spec.AU_BASE + 2 * c + 1] & 15 for c in range(4, 11)]
        assert max(levels) - min(levels) <= 1, levels                # (S2: the level dealt, no voice more than one above another)
        wrong += not np.array_equal(np.asarray(m.audio()).astype(np.int64).ravel()[:800], want)
    assert d[sym["music_ok"]] == 1 and on >= 380, (d[sym["music_ok"]], on)      # (the card's pages there 95% of the time)
    assert quiet >= 60 and wrong == 0, (quiet, wrong)
    assert d[spec.TEX_SRC] == 0 and d[sym["seal_page_loaded"]] == 2             # (the seal's page loaded once: its words the buffer)


def test_without_the_cards_file_the_record_plays_as_it_did(song, monkeypatch):
    """no file (zeros where its head should be): the card's voices walk the cart's page, the record's loudness kept,
    and nothing more is asked of the card"""
    monkeypatch.setattr(gpu, "render", lambda *a, **k: np.zeros((spec.H, spec.W, 3), np.uint8))
    m, sym = _machine(song, whole_file=False)
    m.vm.sd[7] = [0] * 64
    d = m.vm.dmem
    for f in range(500):
        m.frame(0)
        assert not d[sym["music_on"]]
    assert d[sym["music_ok"]] == 2
    assert [(d[spec.AU_BASE + 2 * c + 1] >> 8) & 7 for c in range(4, 11)] == [1] * 7
