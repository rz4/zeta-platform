"""P127: THE PALACE'S HUD IN PLATES (the player: "Why cant we have nice font with the plates?" -- and, asked for a
lettering: "Something resmebling resudent evil"). Original lettering in that spirit -- heavy, worn serif capitals in
blood, and a heart monitor for his condition -- drawn here once, at build time, as plate words: (z16 << 16) | 5:5:5
colour, depth 0 (before everything); bit 15 (spec.PLATE_CLEAR) set is a pixel that is not there. A plate has no blending, so every edge is a hard cut: the wear and the drips
are made of that.

    images()  -> (words, layout): the words, laid end to end, and where each image starts and its size
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SERIF = "/usr/share/fonts/noto/NotoSerif-Black.ttf"          # (heavy serif capitals; SIL Open Font License)
SERIF_BOLD = "/usr/share/fonts/noto/NotoSerif-Bold.ttf"
RANKS = ("D", "C", "B", "A", "S", "SS", "SSS")
BADGE_W, BADGE_H = 112, 46
ECG_WIN, ECG_H, ECG_PERIOD = 112, 30, 128                  # the window shown, its height, one beat's run of strip
WORD_W, WORD_H = 64, 12
CONDS = (("FINE", (60, 236, 96)), ("CAUTION", (250, 176, 30)), ("DANGER", (255, 36, 28)))
# (D, C dirty bone; B rust; A deep red; S up: blood, wetter and brighter, SSS white-hot at its heart)
RANK_INK = [((120, 112, 104), (70, 64, 60)), ((214, 200, 176), (120, 108, 90)), ((178, 96, 48), (96, 44, 20)),
            ((170, 24, 20), (80, 8, 8)), ((220, 28, 22), (100, 6, 6)), ((240, 36, 26), (110, 4, 4)),
            ((255, 236, 200), (200, 10, 10))]
RANK_DRIPS = (0, 0, 1, 2, 4, 6, 9)


def _to_words(rgba):
    """an RGBA array (alpha 0 or 255) -> plate words, row-major (not there: PLATE_CLEAR, bit 15)"""
    a = rgba[..., 3] > 127
    r, g, b = (rgba[..., i].astype(np.int64) >> 3 for i in range(3))
    return np.where(a, (r << 10) | (g << 5) | b, 1 << 15).reshape(-1)


def _badge(text, k, rng):
    """one rank's badge: the letters right-aligned, a dark rim, a gradient of the ink, worn, and drips"""
    S = 4                                                   # drawn four times over, cut hard on the way down
    W, H = BADGE_W * S, BADGE_H * S
    font = ImageFont.truetype(SERIF, int(34 * S))
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    x0, y0 = W - tw - 3 * S - bb[0], 2 * S - bb[1]
    d.text((x0, y0), text, font=font, fill=255)
    ink = np.array(m) > 127
    # drips: from the bottom edge of the letters, straight down, a round end
    rows = np.where(ink.any(1))[0]
    bottom = rows.max() if len(rows) else H // 2
    cols = np.where(ink[bottom - 2 * S])[0]
    for _ in range(RANK_DRIPS[k] if len(cols) else 0):
        cx = int(rng.choice(cols))
        ln = int(rng.integers(3 * S, (BADGE_H * S - bottom) - 1))
        w = int(rng.integers(S, 2 * S + 1))
        y = bottom - 2 * S
        ink[y:y + ln, max(0, cx - w // 2):cx + (w + 1) // 2] = True
        yy, xx = np.ogrid[:H, :W]
        ink |= (xx - cx) ** 2 + (yy - (y + ln)) ** 2 <= (w * 0.9) ** 2
    # the rim: two pixels (of the final) round the ink
    from scipy.ndimage import binary_dilation, binary_erosion
    rim = binary_dilation(ink, iterations=2 * S) & ~ink
    # wear: specks out of the ink (not out of the rim -- the shape holds)
    wear = rng.random((H // S, W // S)) < (0.10 if k < 4 else 0.06)
    wear = np.kron(wear, np.ones((S, S), bool)) & binary_erosion(ink, iterations=S)
    # down to size: a pixel is ink, rim or nothing by its majority
    def dn(b):
        return b.reshape(BADGE_H, S, BADGE_W, S).mean((1, 3)) > 0.5
    ink_s, rim_s, wear_s = dn(ink), dn(rim), dn(wear)
    hi, lo = (np.array(c, float) for c in RANK_INK[k])
    t = np.linspace(0, 1, BADGE_H)[:, None, None]
    col = hi * (1 - t) + lo * t
    if k == 6:                                              # (SSS: blood with a white-hot core along the top of each stroke)
        core = ink_s & ~np.roll(ink_s, 2, 0)
        col = np.where(core[..., None], np.array((255, 244, 220.0)), np.broadcast_to(np.array((214, 18, 14.0)) * (1 - t) + np.array((120, 0, 0.0)) * t, col.shape))
    out = np.zeros((BADGE_H, BADGE_W, 4), np.uint8)
    out[rim_s & ~ink_s] = (14, 4, 4, 255)
    sel = ink_s & ~wear_s
    out[sel, :3] = np.clip(np.broadcast_to(col, (BADGE_H, BADGE_W, 3))[sel], 0, 255)
    out[sel, 3] = 255
    out[ink_s & wear_s] = (30, 6, 6, 255)                   # (worn to the dark under it)
    return out


def _beat(n, amp, rng):
    """one PQRST beat over n pixels: heights in [-1, 1]"""
    x = np.arange(n) / n
    g = lambda c, w, a: a * np.exp(-((x - c) / w) ** 2)
    return g(0.20, 0.035, 0.18) - g(0.36, 0.012, 0.25) + g(0.40, 0.014, 1.0) * amp - g(0.44, 0.014, 0.40) + g(0.66, 0.06, 0.30)


def _ecg(rgb, beats, amp, rng):
    """the strip: ECG_PERIOD + ECG_WIN wide, so any window of ECG_WIN starting within the period is whole"""
    W = ECG_PERIOD + ECG_WIN
    img = np.zeros((ECG_H, W, 4), np.uint8)
    img[...] = (6, 12, 10, 255)                             # the monitor's black, a touch of green
    for gx in range(0, W, 8):                               # its grid, faint
        img[:, gx, :3] = (14, 28, 22)
    for gy in range(2, ECG_H, 8):
        img[gy, :, :3] = (14, 28, 22)
    img[0, :, :3] = img[-1, :, :3] = (40, 44, 40)           # its frame, top and bottom
    per = ECG_PERIOD // beats
    trace = np.concatenate([_beat(per, amp, rng) for _ in range(beats)])
    trace = np.concatenate([trace, trace[:ECG_WIN]])
    mid = ECG_H * 0.62
    ys = np.clip(np.round(mid - trace * (ECG_H * 0.45)), 2, ECG_H - 3).astype(int)
    hi = np.array(rgb, float)
    for x in range(W):
        y0, y1 = sorted((ys[x], ys[x - 1] if x else ys[x]))
        for y in range(y0 - 1, y1 + 2):                     # a glow a pixel wide, dimmer
            if 1 <= y < ECG_H - 1:
                img[y, x, :3] = np.maximum(img[y, x, :3], (hi * 0.35).astype(np.uint8))
        img[y0:y1 + 1, x, :3] = hi.astype(np.uint8)
    return img


def _cond_word(text, rgb):
    S = 4
    font = ImageFont.truetype(SERIF_BOLD, 11 * S)
    m = Image.new("L", (WORD_W * S, WORD_H * S), 0)
    d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), text, font=font)
    d.text((S - bb[0], (WORD_H * S - (bb[3] - bb[1])) // 2 - bb[1]), text, font=font, fill=255)
    ink = (np.array(m) > 127).reshape(WORD_H, S, WORD_W, S).mean((1, 3)) > 0.45
    out = np.zeros((WORD_H, WORD_W, 4), np.uint8)
    out[ink] = (*rgb, 255)
    return out


def images(seed=126):
    rng = np.random.default_rng(seed)
    parts, layout, at = [], {}, 0

    def add(name, arr):
        nonlocal at
        w = _to_words(arr)
        layout[name] = (at, arr.shape[1], arr.shape[0])
        parts.append(w)
        at += len(w)
    for k, r in enumerate(RANKS):
        add(f"rank{k}", _badge(r, k, rng))
    for k, ((t, rgb), (beats, amp)) in enumerate(zip(CONDS, ((1, 1.0), (2, 0.85), (2, 0.6)))):
        add(f"ecg{k}", _ecg(rgb, beats, amp, rng))
        add(f"word{k}", _cond_word(t, rgb))
    words = np.concatenate(parts).astype(np.int64)
    return words, layout


if __name__ == "__main__":                                    # (a look: python3 games/tnd/hud_plates.py out.png)
    import sys
    rng = np.random.default_rng(126)
    tiles = [_badge(r, k, rng) for k, r in enumerate(RANKS)]
    ecgs = [_ecg(rgb, b, a, rng) for (t, rgb), (b, a) in zip(CONDS, ((1, 1.0), (2, 0.85), (2, 0.6)))]
    wordi = [_cond_word(t, rgb) for t, rgb in CONDS]
    W = max(BADGE_W * 4, ECG_PERIOD + ECG_WIN)
    H = BADGE_H * 2 + 3 * (ECG_H + WORD_H + 4)
    sheet = np.zeros((H, W, 3), np.uint8); sheet[...] = (60, 14, 14)
    for i, t in enumerate(tiles):
        y, x = (i // 4) * BADGE_H, (i % 4) * BADGE_W
        a = t[..., 3] > 0
        sheet[y:y + BADGE_H, x:x + BADGE_W][a] = t[..., :3][a]
    y = BADGE_H * 2
    for e, w in zip(ecgs, wordi):
        sheet[y:y + ECG_H, :e.shape[1]] = e[..., :3]
        a = w[..., 3] > 0
        sheet[y + ECG_H:y + ECG_H + WORD_H, :WORD_W][a] = w[..., :3][a]
        y += ECG_H + WORD_H + 4
    Image.fromarray(sheet).resize((W * 3, H * 3), Image.NEAREST).save(sys.argv[1])
    words, layout = images()
    print(len(words), "words;", {k: v for k, v in layout.items()})
