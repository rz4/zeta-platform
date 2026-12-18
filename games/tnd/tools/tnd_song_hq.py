# THE TND RECORD, FOR THE CARD: the same cut as games/tnd/tools/tnd_song.py (the archive's sections, its bars, its folded seams)
# but baked for SEVERAL PAGES A FRAME, each walked by its own voices a fraction of a sample apart, their values chosen
# together -- least squares against the 48 kHz original, through the machine's own walk -- so that what the mixer sums
# is the record and not its staircase. (docs/research/SD-LIBRARY.md: the music from the card; the player: "improve the quality
# if you can too".)
#
# WHY PAGES APART IN TIME AND NOT FINER SAMPLES: measured on the record's chorus (signal over error, dB; under 4 kHz /
# 4-7.5 kHz / 7.5-15 kHz): one page 27.6 / 7.8 / none; a second page of FINER values at the same instants changes
# nothing (the error is the hold's, not the byte's); a second page HALF A SAMPLE LATER 39.9 / 18.7 / 5.1; three, a
# third apart, 41.6 / 26.9 / 9.7.
#
# THE WALK. Page k's voices are held back k/N of a sample for the whole frame and let go at its last tick, so every
# frame begins and ends with all voices together and nothing depends on a phase kept from before: the frame's first
# increment is the law's less the delay, and its last is the law's plus it (zeta/bakepcm.inc_law; three events a
# voice). The index each tick reads is computed here exactly as zeta/audio.py walks it.
#
# Third-party media: the source stays outside the repository; the bake is assets/tnd/song_hq.npz (gitignored), and
# the card's file is written from it by games/tnd/gen_tnd.py's build.
#
#   python3 games/tnd/tools/tnd_song_hq.py [path/to/Set It Off.mp3] [--pages 2] [--listen DIR]

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from zeta import bakepcm, spec  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OPT = {a.split("=")[0]: (a.split("=") + ["1"])[1] for a in sys.argv[1:] if a.startswith("--")}
SRC = Path(ARGS[0] if ARGS else ROOT.parent / "archive" / "TND" / "Set It Off.mp3")
OUT = ROOT / "assets" / "tnd" / "song_hq.npz"
# (imported with no word of how many -- a test, the cart's build -- it is the bake's own count)
PAGES = int(OPT["--pages"]) if "--pages" in OPT else (int(np.load(OUT)["pages"]) if OUT.is_file() else 2)
SPF, W, HZ = spec.SAMPLES_PER_FRAME, spec.WAV_W, spec.SND_HZ
# the voices of each page and their level at full bus (x 8 a step of the byte: zeta/audio.py)
# (two pages: the first is THE CART'S, five voices; the second THE CARD'S, two voices half a sample later -- and when
#  the card has not brought it those two voices walk the first page as they always did, the record's loudness kept)
# (FOUR -- S4: the walk's matrix is then whole, 800 of 800: the voices can say any 48 kHz frame exactly, and what is
#  left is the byte's rounding. Three leave it 766 of 800 -- a ceiling of 29 dB however the values are chosen.)
VOICES = {2: ((4, 5, 6, 7, 8), (9, 10)), 3: ((4, 5, 6), (7, 8), (9, 10)), 4: ((4, 5), (6, 7), (8, 9), (10,))}[PAGES]
LEVEL = {2: (11, 11), 3: (11, 11, 11), 4: (11, 11, 11, 11)}[PAGES]         # (three: the cart's three voices, and two pairs a third and two thirds behind)
GAIN = [len(v) * l * 8 for v, l in zip(VOICES, LEVEL)]
DELAY = [round(k * 65536 / PAGES) for k in range(PAGES)]      # of a sample, in the phase's sixteen low bits

# the archive's sections (seconds) and grid, verbatim (games/tnd/tools/tnd_song.py)
SECTIONS = {
    "intro": (6.23, 18.04), "lift": (20.0, 25.91), "drive": (27.87, 39.68),
    "chorus": (59.35, 75.09), "verse": (75.09, 92.79),
    "surge": (100.66, 126.23), "breakdown": (130.17, 145.91),
    "climax": (165.6, 201.0)}
REPRISE_TAIL = (206.3, 207.6)
BPM, BEAT0_S, LOOP_XF_S = 122.0, 0.332, 0.040
ORDER = ("tail", "intro", "lift", "drive", "chorus", "verse", "surge", "breakdown", "climax")
PCM = bakepcm.PCM_HZ                                          # 15,360: the grid the cart's cut was made on


def walk_law():
    """(inc_a, inc_b, split): the walk that ends a frame EXACTLY where it began. zeta/bakepcm.inc_law lands one unit
    short each frame, so a voice creeps a 65,536th of a sample a frame -- nothing to one page of bytes, but these
    pages are solved against where every tick reads, and after ten minutes the creep is half a sample. 2^24 a frame,
    to the unit: 384 ticks at 20,971 and 416 at 20,972 -- FROM ONE UNIT BEFORE A PAGE'S START, where the law's own
    walk leaves a voice after its first frame (the cart walks that one frame by the law, then by this). From nothing
    the last tick would come round to the page's first byte again: one tick a frame that no values can make right,
    which alone is a ceiling of 29 dB (tried: the whole record fell from 43.3 to 28.6)."""
    ia = (1 << 24) // SPF
    return ia, ia + 1, SPF - ((1 << 24) - SPF * ia)


def schedule(delay):
    """a held-back voice's increments: (the frame's register value, [(tick, inc)] events)"""
    ia, ib, split = walk_law()
    if not delay:
        return ia, [(split, ib)]
    return ia - delay, [(1, ia), (split, ib), (SPF - 1, ib + delay)]


def index_map(delay):
    inc, ev = schedule(delay)
    ev = dict(ev)
    ph, out = (1 << 24) - 1, np.empty(SPF, np.int64)           # (one unit before the page: see walk_law)
    for s in range(SPF):
        inc = ev.get(s, inc)
        ph = (ph + inc) & 0xFFFFFF
        out[s] = (ph >> 16) & (W - 1)
    assert ph == (1 << 24) - 1, ph                            # (every voice ends the frame where it began)
    return out


MAPS = [index_map(d) for d in DELAY]


_WALK = np.concatenate([GAIN[k] * np.eye(W)[MAPS[k]] for k in range(PAGES)], 1)   # (SPF, PAGES * W): what the mixer sums
_WALK_INV = np.linalg.pinv(_WALK)
_WALK_SQ = (_WALK ** 2).sum(0)


def solve(t, sweeps=5):
    """t: (frames, SPF) the target in the mixer's units -> one (frames, W) int8 a page.
    THE EXACT LEAST SQUARES a frame (the walk is the same matrix every frame), rounded into the byte, and then each
    value in turn given its best whole step against what the rest leave -- a few sweeps. (S1's solver rounded a page
    at a time against the others, ten passes: on three pages 24.6 dB where this reaches 27.7; on four, 43.8.)"""
    v = np.clip(np.round(t @ _WALK_INV.T), -128, 127)
    for sweep in range(sweeps):
        r = t - v @ _WALK.T
        for j in np.random.default_rng(sweep).permutation(_WALK.shape[1]):
            if _WALK_SQ[j] == 0:
                continue
            nv = np.clip(v[:, j] + np.round((r @ _WALK[:, j]) / _WALK_SQ[j]), -128, 127)
            dv = nv - v[:, j]
            if dv.any():
                r -= np.outer(dv, _WALK[:, j])
                v[:, j] = nv
    return [v[:, k * W:(k + 1) * W].astype(np.int8) for k in range(PAGES)]


def heard(pages):
    """what the mixer sums of these pages (zeta/audio.py: the sum, >> 2), 48 kHz"""
    return (sum(GAIN[k] * pages[k].astype(np.int64)[:, MAPS[k]] for k in range(PAGES)) >> 2).ravel()


def decode(path, hz):
    if not shutil.which("ffmpeg"):
        sys.exit("tnd_song_hq needs ffmpeg")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(hz), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float64)


def fold(seg, period, xf):
    t = np.arange(xf) / xf
    loop = seg[:period].copy()
    loop[:xf] = seg[:xf] * np.sqrt(t) + seg[period:period + xf] * np.sqrt(1 - t)
    return loop


def cut(full):
    """the cart's own cut (games/tnd/tools/tnd_song.py, on the 15,360 Hz grid), taken from the 48 kHz record"""
    k48 = HZ / PCM
    beat = round(PCM * 60.0 / BPM)
    bar, beat0, xf = beat * 4, int(BEAT0_S * PCM), int(LOOP_XF_S * HZ)
    parts, bars = {}, {}
    for name, (a, b) in SECTIONS.items():
        start = int(a * PCM)
        snapped = max(0, beat0 + round((start - beat0) / bar) * bar)
        nbars = max(1, round((int(b * PCM) - start) / bar))
        frames = round(nbars * bar / W)
        s48 = round(snapped * k48)
        parts[name] = fold(full[s48:s48 + frames * SPF + xf], frames * SPF, xf)
        bars[name] = nbars
    a48 = round(int(REPRISE_TAIL[0] * PCM) * k48)
    n = (int(REPRISE_TAIL[1] * PCM) - int(REPRISE_TAIL[0] * PCM)) // W
    tail = full[a48:a48 + n * SPF].copy()
    tail[-xf:] *= np.sqrt(1 - np.arange(xf) / xf)
    parts["tail"] = tail
    return parts, bars


# EVERY SECTION IS BAKED TO FILL THE BYTE AND PLAYED AT ITS OWN LEVEL (S2, S4). The record's intro -- rank D's -- peaks
# at 24% of the record's height: baked at the record's scale it used under six of a byte's eight bits (the player, of
# S1 on glass: "still a bit of crackling, most noticable on the D rank"). And a section at the byte's very edge has no
# room for the differences between its pages that say its treble: the chorus is 39.1 dB at the edge and 44.6 a fifth
# under it. So each section is scaled to peak at HEADROOM of the byte, and its voices' level (in forty-ninths of the
# old full level: seven voices at 7) is set to give the loudness back: level x scale is the same for every section.
# The reprise runs from the tail through the intro as ONE section at one level, so the intro is baked twice: at its
# own level (`introq`) and at the tail's (`intro`, the reprise's).
FULL_49 = 49                                                  # seven voices at level 7: the record's loudness to keep
HEADROOM = 0.80


def level_for(peak):
    """the section's level in forty-ninths: the least at which, scaled to keep its loudness, it peaks under HEADROOM"""
    return max(1, min(105, int(np.ceil(FULL_49 * peak / HEADROOM))))


def main():
    parts, bars = cut(decode(SRC, HZ))
    pk = np.percentile(np.abs(np.concatenate(list(parts.values()))), 99.95)
    full_scale = 127.0 * sum(GAIN)
    out, err, sig, level = {}, 0.0, 0.0, {}
    peak = {n: float(np.percentile(np.abs(parts[n]), 99.95)) / pk for n in ORDER}
    level = {n: level_for(peak[n]) for n in ORDER}
    bakes = [(n, n, level[n]) for n in ORDER if n != "intro"] + [("intro", "intro", level["tail"]), ("introq", "intro", level["intro"])]
    def bake(src, lv):
        t = (parts[src] * (full_scale / pk) * (FULL_49 / lv)).reshape(-1, SPF)
        pages = solve(t)
        e = heard(pages) * 4.0 - t.ravel()
        return t, pages, e, 10 * np.log10((t ** 2).sum() / (e ** 2).sum())
    for i, (name, src, lv) in enumerate(bakes):
        t, pages, e, snr = bake(src, lv)
        # (the peak is the 99.95th hundredth: a section of sharp blows -- the lift -- still met the byte's edge at
        #  it. Where the bake is poor, quieter bakes are tried, and the best kept.)
        if snr < 40 and name != "intro":
            for lv2 in sorted({min(105, round(lv * f)) for f in (1.3, 1.6, 1.9)} - {lv}):
                cand = bake(src, lv2)
                if cand[3] > snr + 0.5:
                    t, pages, e, snr, lv = *cand, lv2
            bakes[i] = (name, src, lv)
            level[src if name != "introq" else "intro"] = lv
        if name != "intro":
            err, sig = err + float((e ** 2).sum()), sig + float((t ** 2).sum())
        for k in range(PAGES):
            out[f"{name}_{k}"] = pages[k]
        print(f"  {name:11s} {len(t):5d} frames  {len(t) / 60:6.2f} s  level {lv:3d}/49  peak {peak[src] * FULL_49 / lv:.2f}"
              f"  signal over error {10 * np.log10((t ** 2).sum() / (e ** 2).sum()):.1f} dB" + (f"  {bars[src]} bars" if src in bars else ""))
    level["introq"] = level["intro"]
    level["intro"] = level["tail"]
    frames = [len(out[f"{n}_0"]) for n in ORDER]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, order=np.array(ORDER), frames=np.array(frames), bars=np.array([bars.get(n, 0) for n in ORDER]),
                        levels49=np.array([level[n] for n in ORDER]), introq_level49=level["introq"],
                        pages=PAGES, gain=np.array(GAIN), delay=np.array(DELAY), level=np.array(LEVEL),
                        voices=np.array([",".join(map(str, v)) for v in VOICES]), **out)
    print(f"  {PAGES} pages a frame, gains {GAIN}, {sum(frames)} frames = {sum(frames) / 60:.1f} s = "
          f"{sum(frames) * PAGES * spec.WAV_WORDS:,} words on the card; signal over error {10 * np.log10(sig / err):.1f} dB")
    print(f"wrote {OUT}")
    if "--listen" in OPT:                                     # (to hear it: the chorus as the mixer would sum it)
        import wave
        d = Path(OPT["--listen"]); d.mkdir(parents=True, exist_ok=True)

        def wav(path, y):
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ)
                w.writeframes(np.clip(y, -32768, 32767).astype("<i2").tobytes())
        sec = "chorus"
        wav(d / f"new-{PAGES}-pages.wav", heard([out[f"{sec}_{k}"] for k in range(PAGES)]))
        wav(d / "original.wav", parts[sec] * (full_scale / pk) / 4)
        old = np.load(ROOT / "assets" / "tnd" / "song.npz")
        m0 = index_map(0)
        wav(d / "today.wav", (old[sec].reshape(-1, W).astype(np.int64)[:, m0] * (7 * 11 * 8) >> 2).ravel())
        print(f"  to hear: {d}/original.wav, today.wav, new-{PAGES}-pages.wav")


if __name__ == "__main__":
    main()
