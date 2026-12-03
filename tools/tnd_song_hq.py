# THE TND RECORD, FOR THE CARD: the same cut as tools/tnd_song.py (the archive's sections, its bars, its folded seams)
# but baked for SEVERAL PAGES A FRAME, each walked by its own voices a fraction of a sample apart, their values chosen
# together -- least squares against the 48 kHz original, through the machine's own walk -- so that what the mixer sums
# is the record and not its staircase. (docs/SD-LIBRARY.md: the music from the card; the player: "improve the quality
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
#   python3 tools/tnd_song_hq.py [path/to/Set It Off.mp3] [--pages 2] [--listen DIR]

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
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
VOICES = {2: ((4, 5, 6, 7, 8), (9, 10)), 3: ((4, 5, 6), (7, 8), (9, 10))}[PAGES]
LEVEL = {2: (11, 11), 3: (11, 11, 11)}[PAGES]         # (three: the cart's three voices, and two pairs a third and two thirds behind)
GAIN = [len(v) * l * 8 for v, l in zip(VOICES, LEVEL)]
DELAY = [round(k * 65536 / PAGES) for k in range(PAGES)]      # of a sample, in the phase's sixteen low bits

# the archive's sections (seconds) and grid, verbatim (tools/tnd_song.py)
SECTIONS = {
    "intro": (6.23, 18.04), "lift": (20.0, 25.91), "drive": (27.87, 39.68),
    "chorus": (59.35, 75.09), "verse": (75.09, 92.79),
    "surge": (100.66, 126.23), "breakdown": (130.17, 145.91),
    "climax": (165.6, 201.0)}
REPRISE_TAIL = (206.3, 207.6)
BPM, BEAT0_S, LOOP_XF_S = 122.0, 0.332, 0.040
ORDER = ("tail", "intro", "lift", "drive", "chorus", "verse", "surge", "breakdown", "climax")
PCM = bakepcm.PCM_HZ                                          # 15,360: the grid the cart's cut was made on


def schedule(delay):
    """a held-back voice's increments: (the frame's register value, [(tick, inc)] events)"""
    ia, ib, split = bakepcm.inc_law()
    if not delay:
        return ia, [(split, ib)]
    return ia - delay, [(1, ia), (split, ib), (SPF - 1, ib + delay)]


def index_map(delay):
    inc, ev = schedule(delay)
    ev = dict(ev)
    ph, out = (1 << 24) - 1, np.empty(SPF, np.int64)
    for s in range(SPF):
        inc = ev.get(s, inc)
        ph = (ph + inc) & 0xFFFFFF
        out[s] = (ph >> 16) & (W - 1)
    assert ph == (1 << 24) - 2, ph                            # (every voice ends the frame where the law's does)
    return out


MAPS = [index_map(d) for d in DELAY]


def solve(t, iters=10):
    """t: (frames, SPF) the target in the mixer's units -> one (frames, W) int8 a page"""
    M = [np.eye(W)[m] for m in MAPS]
    cnt = [np.maximum(m.sum(0), 1) for m in M]
    v = [np.zeros((len(t), W)) for _ in MAPS]
    for _ in range(iters):
        for k, g in enumerate(GAIN):
            r = t - sum(GAIN[j] * v[j][:, MAPS[j]] for j in range(PAGES) if j != k)
            v[k] = np.clip(np.round((r @ M[k]) / cnt[k] / g), -128, 127)
    return [x.astype(np.int8) for x in v]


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
    """the cart's own cut (tools/tnd_song.py, on the 15,360 Hz grid), taken from the 48 kHz record"""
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


# A QUIET SECTION IS BAKED LOUD AND PLAYED SOFT (S2; the player, of S1 on glass: "sounds better still a bit of crackling,
# most noticable on the D rank"). The record's intro -- rank D's -- peaks at 24% of the record's height: under six of
# a byte's eight bits, its steps four times as coarse against the music as the chorus's. A section whose peak leaves
# room is baked `7 / v` times as loud and its voices set to level v of 7 at full bus: the same loudness, finer steps.
# Such a bake is `<name>q`; the plain one is kept where another section runs through it (the reprise, through the
# intro).
FULL_LEVEL = 7                                                # a voice's level at full bus today (11 x 176 >> 8)


def quiet_level(peak):
    """the least level of FULL_LEVEL at which the section, made that much louder, still fits the byte"""
    return max(1, min(FULL_LEVEL, int(np.ceil(FULL_LEVEL * peak / 0.98))))


def main():
    parts, bars = cut(decode(SRC, HZ))
    pk = np.percentile(np.abs(np.concatenate(list(parts.values()))), 99.95)
    full_scale = 127.0 * sum(GAIN)
    out, err, sig, level = {}, 0.0, 0.0, {}
    for name in ORDER:
        t = (parts[name] * (full_scale / pk)).reshape(-1, SPF)
        peak = float(np.percentile(np.abs(t), 99.95)) / full_scale
        v = quiet_level(peak) if name != "tail" else FULL_LEVEL
        level[name] = v
        for tag, k_ in (("", 1.0),) + ((("q", FULL_LEVEL / v),) if v < FULL_LEVEL else ()):
            pages = solve(t * k_)
            e = heard(pages) * 4.0 - (t * k_).ravel()
            if tag or v == FULL_LEVEL:
                err, sig = err + float((e ** 2).sum()), sig + float(((t * k_) ** 2).sum())
            for k in range(PAGES):
                out[f"{name}{tag}_{k}"] = pages[k]
            print(f"  {name + tag:11s} {len(t):5d} frames  {len(t) / 60:6.2f} s  level {v if tag or v == FULL_LEVEL else FULL_LEVEL} of {FULL_LEVEL}"
                  f"  peak {peak * k_:.2f}  signal over error {10 * np.log10(((t * k_) ** 2).sum() / (e ** 2).sum()):.1f} dB"
                  + (f"  {bars[name]} bars" if name in bars else ""))
    frames = [len(out[f"{n}_0"]) for n in ORDER]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, order=np.array(ORDER), frames=np.array(frames), bars=np.array([bars.get(n, 0) for n in ORDER]),
                        levels=np.array([level[n] for n in ORDER]), full_level=FULL_LEVEL,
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
