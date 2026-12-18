"""THE PALACE'S HUD IN PLATES.

P127 (the player: "Why cant we have nice font with the plates?" -- the lettering: "Something resmebling resudent
evil") drew a worn blood serif and a boxed heart monitor. P128 (the player: "Would be great if it was slieaker and
less obstructive and also if the font was more like the sigils style. it not all yet cohesive, and it would be cool if
we cluld see the combo string"): one lettering for everything, cut the way the seal's script in the plaza floor is cut
(P122) -- straight strokes and their diagonals only, between thin rules, in the old red; thinner and smaller; the
monitor is its trace and nothing round it; and the combo string, a column of a sigil for every way that paid.

Plate words: (z16 << 16) | 5:5:5 colour, depth 0 (before everything); bit 15 (spec.PLATE_CLEAR) set is a pixel that
is not there. A plate has no blending: every edge is a hard cut.

    images()  -> (words, layout): the far memory's images, laid end to end -- the rank's band (7), the monitor's
                 strip (3 conditions), the combo's count (100) -- and where each starts and its size
    cells()   -> (words, w, h): the combo string's sigils, CELL_N kinds x 4 inks, each w x h, end to end -- the cart
                 moves one into the far memory's column when a way pays
"""
import os

import numpy as np
from PIL import Image, ImageDraw

# ---- THE SEAL'S INKS (gen_tnd.py, P122: its rules 14,1,2 and its script 31,4,5 in 5:5:5) --------------------------
OLD_RED = (248, 36, 44)
RULE = (112, 10, 18)
RIM = (12, 3, 4)
BONE = (232, 216, 192)
EMBER = (240, 166, 44)
WHITE_HOT = (255, 246, 226)
# the rank's ink, D to SSS: from the rule's dark red up to the script's, SSS white-hot at its heart
RANK_INK = [(118, 26, 30), (150, 32, 36), (186, 34, 40), (220, 36, 42), OLD_RED, (255, 70, 60), WHITE_HOT]
RANKS = ("D", "C", "B", "A", "S", "SS", "SSS")

# ---- THE LETTERING: strokes on a 4 x 6 grid, straight or at 45 degrees, as the seal's are ---------------------------
GLYPH = {
    "D": [[(0, 0), (3, 0), (4, 1), (4, 5), (3, 6), (0, 6), (0, 0)]],
    "C": [[(4, 0), (1, 0), (0, 1), (0, 5), (1, 6), (4, 6)]],
    "B": [[(0, 3), (3, 3), (4, 2), (4, 1), (3, 0), (0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3)]],
    "A": [[(0, 6), (0, 2), (2, 0), (4, 2), (4, 6)], [(0, 4), (4, 4)]],
    "S": [[(4, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (0, 6)]],
    "X": [[(0, 1), (4, 5)], [(4, 1), (0, 5)]],
    "0": [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)], [(1, 4), (3, 2)]],
    "1": [[(1, 1), (2, 0), (2, 6)], [(1, 6), (3, 6)]],
    "2": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (0, 6), (4, 6)]],
    "3": [[(0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1, 3)], [(3, 3), (4, 4), (4, 5), (3, 6), (0, 6)]],
    "4": [[(3, 6), (3, 0), (0, 3), (0, 4), (4, 4)]],
    "5": [[(4, 0), (0, 0), (0, 3), (3, 3), (4, 4), (4, 5), (3, 6), (0, 6)]],
    "6": [[(3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)]],
    "7": [[(0, 0), (4, 0), (4, 1), (2, 3), (2, 6)]],
    "8": [[(1, 3), (0, 2), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1, 3), (0, 4), (0, 5), (1, 6), (3, 6),
           (4, 5), (4, 4), (3, 3)]],
    "9": [[(4, 3), (1, 3), (0, 2), (0, 1), (1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6)]],
}

GLYPH.update({
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 3), (2, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(1, 0), (3, 0)], [(1, 6), (3, 6)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (1, 3), (4, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3.5), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]],
    "P": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)]],
    "R": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)], [(2, 3), (4, 6)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)]],
    "V": [[(0, 0), (0, 3), (2, 6), (4, 3), (4, 0)]],
    "W": [[(0, 0), (0, 6), (2, 4), (4, 6), (4, 0)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "'": [[(1, 0), (1, 2)]],
    "J": [[(4, 0), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "|": [[(1, 1), (1, 5)], [(2.4, 1), (2.4, 5)]],         # (the tank's mark)
    ">": [[(0, 1), (2, 3), (0, 5)], [(2, 1), (4, 3), (2, 5)]],   # (the run's)
    "^": [[(2, 1), (4, 3), (2, 5), (0, 3), (2, 1)]],          # (the boxer's)
    " ": [],
})

# ---- THE COMBO STRING'S SIGILS: a way's kind (gen_tnd.py's yard_way: a fist's move 0-8, the run's 9-13, the heel
# 14, the sting 15; a round 16 + charged + 2 x from the air), each on a 4 x 4 grid -------------------------------------
_DOT = [[(2, 1.4), (2, 2.6)]]
_RING = [[(2, 0), (4, 2), (2, 4), (0, 2), (2, 0)]]
SIGIL = [
    [[(2, 0), (2, 4)]],                                                   # 0  jab: a stroke
    [[(0, 0), (4, 4)], [(4, 0), (0, 4)]],                                 # 1  cross
    [[(4, 0), (1, 2), (4, 4)], [(1, 0), (1, 4)]],                         # 2  lead hook: in from the left
    [[(0, 0), (3, 2), (0, 4)], [(3, 0), (3, 4)]],                         # 3  rear hook: from the right
    _RING + [[(2, 1), (2, 3)]],                                           # 4  special
    [[(0, 4), (2, 1), (4, 4)]],                                           # 5  lead uppercut
    [[(0, 3), (2, 0), (4, 3)], [(0, 4), (2, 2), (4, 4)]],                 # 6  rear uppercut
    [[(1, 1), (3, 1), (3, 3), (1, 3), (1, 1)]],                           # 7  a shot in the string
    [[(0, 0), (4, 0), (4, 4), (0, 4), (0, 0)], [(2, 2), (2, 2)]],         # 8  ...charged
    [[(2, 0), (2, 4)], [(0, 2), (2, 4), (4, 2)]],                         # 9  the dive
    [[(0, 4), (4, 4)], [(1, 4), (4, 1)]],                                 # 10 the slide
    [[(1, 0), (3, 0), (4, 1), (4, 3), (3, 4), (1, 4), (0, 3), (0, 1), (1, 0)]],   # 11 the handspring
    [[(0, 4), (4, 4)], [(2, 0), (2, 4)], [(0, 2), (2, 0), (4, 2)]],       # 12 the slam
    [[(0, 4), (4, 0)], [(2, 0), (4, 0), (4, 2)]],                         # 13 the lance
    [[(0, 0), (2, 3), (4, 0)], [(0, 4), (4, 4)]],                         # 14 the heel
    [[(3, 0), (1, 2), (3, 2), (1, 4)]],                                   # 15 the sting
    _DOT,                                                                 # 16 a round
    _RING + _DOT,                                                         # 17 ...charged
    [[(0, 0), (4, 0)], [(2, 1), (2, 4)]],                                 # 18 a round from the air
    [[(0, 0), (4, 0)], [(2, 1), (4, 3), (2, 5), (0, 3), (2, 1)]],        # 19 ...charged
]
CELL_N = len(SIGIL)
CELL_W, CELL_H = 11, 12                                    # the column's cell: the sigil, and the band's rules either side
CELL_INK = [OLD_RED, EMBER, BONE, WHITE_HOT]               # tank, run, boxer; and the floor's critical stance's
COL_N = 8                                                  # the column shows the last eight

RANK_W, RANK_H = 60, 22
ECG_WIN, ECG_H, ECG_PERIOD = 76, 13, 128                   # the window shown, its height, one beat's run of strip
COUNT_W, COUNT_H = 28, 11
CONDS = (BONE, EMBER, OLD_RED)                             # FINE, CAUTION, DANGER: the trace's ink


def _to_words(rgba):
    """an RGBA array (alpha 0 or 255) -> plate words, row-major (not there: PLATE_CLEAR, bit 15)"""
    a = rgba[..., 3] > 127
    r, g, b = (rgba[..., i].astype(np.int64) >> 3 for i in range(3))
    return np.where(a, (r << 10) | (g << 5) | b, 1 << 15).reshape(-1)


HALO = (16, 2, 6)                                          # (the dark the letters are set in: a wine, not a black)
NIB_ANGLE = np.radians(20)                                 # (the broad nib's: thick downstrokes, hairline across)
SHEAR = 0.2                                                # (the lean: forward)


def _cover(paths, W, H, ox, oy, ux, uy, nib, S=8, shear=SHEAR, base=None):
    """the strokes' COVER of each pixel (0..1): each segment swept by a broad nib, the whole leaned forward about the
    baseline -- drawn S times over and averaged down"""
    m = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(m)
    by = base if base is not None else oy + 6 * uy
    nx, ny = nib / 2 * np.cos(NIB_ANGLE), -nib / 2 * np.sin(NIB_ANGLE)

    def at(x, y):
        X, Y = ox + x * ux, oy + y * uy
        return ((X + shear * (by - Y)) * S, Y * S)
    for path in paths:
        pts = [at(x, y) for x, y in path]
        if len(set(pts)) == 1:
            pts = [pts[0], (pts[0][0] + 0.01, pts[0][1] + 0.01)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            q = [(x0 - nx * S, y0 - ny * S), (x0 + nx * S, y0 + ny * S), (x1 + nx * S, y1 + ny * S), (x1 - nx * S, y1 - ny * S)]
            d.polygon(q, fill=255)
            d.line([(x0, y0), (x1, y1)], fill=255, width=max(1, int(0.8 * S)))   # (a hairline is never lost)
    return np.array(m, float).reshape(H, S, W, S).mean((1, 3)) / 255


def _set(cov, ink, halo=HALO, out=None, thick=1):
    """the cover set in its halo: the edge's half-tones are mixed toward the halo, not the world (a plate cannot blend,
    so the letter carries its own dark to be smooth against). ink: an (H, W, 3) array or a colour"""
    from scipy.ndimage import binary_dilation
    H, W = cov.shape
    if out is None:
        out = np.zeros((H, W, 4), np.uint8)
    lit = cov > 0.06
    ring = (binary_dilation(lit, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool), iterations=thick) & ~lit
            if thick else np.zeros_like(lit))
    ink = np.broadcast_to(np.array(ink, float), (H, W, 3))
    c = np.clip(cov, 0, 1)[..., None] ** 0.8
    col = np.array(halo, float) * (1 - c) + ink * c
    out[ring] = (*halo, 255)
    out[lit, :3] = np.clip(col[lit], 0, 255).astype(np.uint8)
    out[lit, 3] = 255
    return out


def _grad(H, top, bottom, mid=None):
    t = np.linspace(0, 1, H)[:, None, None]
    top, bottom = np.array(top, float), np.array(bottom, float)
    if mid is None:
        g = top * (1 - t) + bottom * t
    else:
        mid = np.array(mid, float)
        g = np.where(t < 0.5, top * (1 - 2 * t) + mid * 2 * t, mid * (2 - 2 * t) + bottom * (2 * t - 1))
    return g


def _text_cover(text, W, H, u, nib, right, gap, top, S=8):
    adv = 4 * u + nib * 0.9 + gap
    x = W - right - len(text) * adv + gap + nib / 2 - 6 * SHEAR * u
    cov = np.zeros((H, W))
    left = x
    for c in text:
        cov = np.maximum(cov, _cover(GLYPH[c], W, H, x, top, u, u, nib, S))
        x += adv
    return cov, left


# the rank's inks, top to bottom: D and C ash and old blood, up to S, SS the script's red lit from above, SSS white-hot
RANK_GRAD = [((150, 120, 112), (70, 30, 32)), ((200, 150, 130), (110, 34, 36)), ((236, 120, 96), (130, 20, 26)),
             ((255, 110, 90), (170, 14, 22)), ((255, 140, 110), OLD_RED, (150, 8, 18)), ((255, 200, 170), (255, 50, 50), (160, 6, 16)),
             (WHITE_HOT, (255, 190, 150), (230, 20, 30))]


def _rank_band(k):
    """the rank, leaned and cut by the nib, white-hot to blood by rank; under it the seal's rule, a hairline ticked as its
    band is, running out to the left the further the higher the rank, a diamond at its end"""
    W, H = RANK_W, RANK_H
    u = 2.6
    cov, x0 = _text_cover(RANKS[k], W, H, u, 3.4, right=2, gap=1.2, top=1.5)
    out = np.zeros((H, W, 4), np.uint8)
    ry = H - 3
    rl = int(max(4, x0 - 4 - 4 * k))
    rule = np.zeros((H, W))
    rule[ry, rl:W - 2] = 1.0
    for x in range(rl + 3, W - 2, 5):
        rule[ry + 1, x] = 0.7
    for dx, dy in ((0, 0), (-1, 0), (-2, 0), (-1, -1), (-1, 1)):
        rule[ry + dy, rl + dx - 1] = 1.0
    _set(rule, (150, 14, 24) if k < 4 else (220, 30, 36), out=out)
    g = RANK_GRAD[k]
    _set(cov, _grad(H, *g) if len(g) == 3 else _grad(H, g[0], g[1]), out=out)
    return out


def _beat(n, amp):
    """one PQRST beat over n pixels: heights in [-1, 1]"""
    x = np.arange(n) / n
    g = lambda c, w, a: a * np.exp(-((x - c) / w) ** 2)
    return g(0.20, 0.035, 0.18) - g(0.36, 0.012, 0.25) + g(0.40, 0.014, 1.0) * amp - g(0.44, 0.014, 0.40) + g(0.66, 0.06, 0.30)


def _ecg(rgb, beats, amp):
    """the trace and nothing round it, smooth in its halo: ECG_PERIOD + ECG_WIN wide, so any window of ECG_WIN within the
    period is whole"""
    W, S = ECG_PERIOD + ECG_WIN, 8
    per = ECG_PERIOD // beats
    trace = np.concatenate([_beat(per, amp) for _ in range(beats)])
    trace = np.concatenate([trace, trace[:ECG_WIN]])
    mid = ECG_H * 0.6
    ys = np.clip(mid - trace * (ECG_H * 0.5), 1.5, ECG_H - 2.5)
    m = Image.new("L", (W * S, ECG_H * S), 0)
    ImageDraw.Draw(m).line([((x + 0.5) * S, (y + 0.5) * S) for x, y in enumerate(ys)], fill=255, width=int(1.1 * S), joint="curve")
    cov = np.array(m, float).reshape(ECG_H, S, W, S).mean((1, 3)) / 255
    hot = np.array(rgb, float) * 0.55 + np.array(WHITE_HOT, float) * 0.45
    ink = _grad(ECG_H, hot, rgb)
    return _set(cov, ink)


def _count(n):
    """the combo's count: x and its digits, leaned, right-aligned (none under two)"""
    if HUDSTYLE:
        return _s2_count(n, COUNT_W)
    out = np.zeros((COUNT_H, COUNT_W, 4), np.uint8)
    if n < 2:
        return out
    cov, x0 = _text_cover(str(n), COUNT_W, COUNT_H, 1.45, 1.9, right=1, gap=0.9, top=0.8)
    xs = _cover(GLYPH["X"], COUNT_W, COUNT_H, x0 - 6.2, 0.8, 1.05, 1.1, 1.3)
    _set(xs, OLD_RED, out=out)
    _set(cov, _grad(COUNT_H, WHITE_HOT, (214, 190, 160)), out=out)
    return out


CELL_GRAD = [((255, 120, 100), (190, 16, 26)), ((255, 220, 140), (220, 120, 20)), ((255, 250, 240), (200, 180, 150)),
             (WHITE_HOT, (255, 120, 90))]


def _cell(kind, ink_k):
    """one sigil of the string, cut by the nib in its stance's ink; the seal's spine, a hairline, joins it to the next"""
    out = np.zeros((CELL_H, CELL_W, 4), np.uint8)
    spine = np.zeros((CELL_H, CELL_W))
    spine[0, CELL_W // 2] = spine[CELL_H - 1, CELL_W // 2] = 0.8
    _set(spine, (150, 14, 24), out=out, thick=0)
    cov = _cover(SIGIL[kind], CELL_W, CELL_H, 2.6, 1.6, 1.45, 1.45, 1.7, shear=0.12, base=CELL_H / 2)
    _set(cov, _grad(CELL_H, *CELL_GRAD[ink_k]), out=out)
    return out


# ---- P128 (redone: "make it look sexy"): the rank's name (set II, his pick), its letter filling toward the next, the
# combo's feed in words ----------------------------------------------------------------------------------------------
RANK_NAMES = ("DUST", "CRUEL", "BUTCHER", "ANATHEMA", "SACRILEGE", "SAINT SLAYER", "SAINTS SHALL SCREAM")
FILL_N = 6                                                 # the letter's fill: 0 (only its shape) .. 5 (whole)
BLOCK_W, BLOCK_H = 124, 31
WAY_WORDS = ("JAB", "CROSS", "HOOK", "HOOK", "HAYMAKER", "UPPERCUT", "UPPERCUT", "SHOT", "BIG SHOT", "DIVE", "SLIDE",
             "SPRING", "SLAM", "LANCE", "HEEL", "STING", "ROUND", "BIG ROUND", "SKY ROUND", "SKY BLAST",
             "KICK", "CRASH")                              # (K1: the boxer's fists in the air; K3: a body met by a wall or a body)
CELL_N = len(WAY_WORDS)
FEED_INKS = 3                                              # paid, spent, the critical stance's
FEED_MARK = ("|", ">", "^")                                # tank, run, boxer
FEED_GRAD = [((255, 130, 110), (190, 16, 26)), ((128, 112, 112), (70, 58, 62)), (WHITE_HOT, (255, 120, 90))]
CELL_W, CELL_H = 68, 9
COL_N = 8                                                  # the ring's cells
FEED_SHOW = 6                                              # the feed shows the last six


# ---- TND_HUDSTYLE=1 (the player, 2026-12-10, from his logo; games/tnd/hud_style.py): the fight's plates in the logo's
# two hands, in the boxes they had -- the rank's block (blade letters 14 x 17, the broken rule, the name in the thin
# capitals), the feed's lines (thin), the combo's count (blade digits 8 x 11). Bone and one red; ash for what is spent;
# a one-pixel dark edge so they read over a lit room. ------------------------------------------------------------------
HUDSTYLE = os.environ.get("TND_HUDSTYLE") == "1"
if HUDSTYLE:
    import hud_style as _hs
S2_EDGE = (16, 6, 8)
S2_DIM_RED, S2_DIM_BONE, S2_SPENT = (104, 26, 24), (96, 88, 86), (120, 108, 104)


def _s2_edge(out):
    """a dark pixel round the ink (4 neighbours), where nothing is drawn"""
    a = out[..., 3] > 0
    n = np.zeros_like(a)
    n[1:] |= a[:-1]; n[:-1] |= a[1:]; n[:, 1:] |= a[:, :-1]; n[:, :-1] |= a[:, 1:]
    m = n & ~a
    out[m] = S2_EDGE + (255,)
    return out


# (the player, of the first bake in the old boxes: "it should match your propsal as close as possible" -- so the boxes
#  are the sheet's: the rank block 136 x 46 (blade letters 22 x 27, the rule, the name tracked 2), FILL_N 5 for the
#  CRAM; the count 47 x 23 (blade digits 17 x 21), and past 99 TWO plates -- the count of its tens, a digit further
#  left, and a plate of its last digit; the feed's line 61 x 10 with no stance mark (the sheet has none: a third of
#  the cells), a red point after the word; BEST and the best rank's letters for the title's foot)
if HUDSTYLE:
    BLOCK_W, BLOCK_H, FILL_N = 136, 46, 4
    COUNT_W, COUNT_H = 47, 23
    CELL_W, CELL_H = 61, 10
UNIT_W = 19
DIGIT_W, DIGIT_H, DIGIT_GAP = 17, 21, 2
BEST_W, BEST_H = 84, 30


def _s2_block(k, lvl):
    W, H = BLOCK_W, BLOCK_H
    out = np.zeros((H, W, 4), np.uint8)
    lw, lh, top = 22, 27, 1
    hot, dim = (_hs.RED, S2_DIM_RED) if k >= 4 else (_hs.BONE, S2_DIM_BONE)
    f = 1.0 if k == 6 else lvl / (FILL_N - 1)
    cut = top + lh - lh * f
    x0 = W - 3 - _hs.blade_w(RANKS[k], lw, 3)
    _hs.blade(out, x0, top, RANKS[k], hot, lw, lh, gap=3, col_fn=lambda y: hot if y >= cut else dim)
    name = RANK_NAMES[k]
    nx0 = W - 3 - _hs.thin_w(name, 2)
    _hs.thin(out, nx0, 38, name, _hs.BONE, track=2)
    _hs.rule(out, max(1, min(nx0, x0 - 40)), W - 3, 33, _hs.RED)
    return _s2_edge(out)


def _s2_cell(kind, stance, ink):
    out = np.zeros((CELL_H, CELL_W, 4), np.uint8)
    word = WAY_WORDS[kind]
    col = (_hs.BONE, S2_SPENT, _hs.RED)[ink]
    x1 = CELL_W - 2
    out[5, x1 - 1:x1 + 1] = (_hs.RED if ink != 1 else S2_SPENT) + (255,)
    tr = 2 if _hs.thin_w(word, 2) <= x1 - 6 else 1
    _hs.thin(out, x1 - 5 - _hs.thin_w(word, tr), 1, word, col, track=tr)
    return _s2_edge(out)


def _s2_count(n, W):
    out = np.zeros((COUNT_H, W, 4), np.uint8)
    if n < 2:
        return out
    t = str(n)
    x0 = W - 1 - _hs.blade_w(t, DIGIT_W, DIGIT_GAP)
    _hs.blade(out, x0, 1, t, _hs.BONE, DIGIT_W, DIGIT_H, gap=DIGIT_GAP)
    _hs.thin(out, x0 - 9, 15, "X", _hs.RED)
    return _s2_edge(out)


def _unit(d):
    """the count's last digit alone (past 99 the count is two plates)"""
    out = np.zeros((COUNT_H, UNIT_W, 4), np.uint8)
    _hs.blade(out, 1, 1, str(d), _hs.BONE, DIGIT_W, DIGIT_H)
    return _s2_edge(out)


def _best(k):
    """the title's foot: BEST, and the best rank's letters, small"""
    out = np.zeros((BEST_H, BEST_W, 4), np.uint8)
    _hs.thin(out, 1, 1, "BEST", _hs.ASH)
    _hs.blade(out, 1, 11, RANKS[k], _hs.RED if k >= 4 else _hs.BONE, 13, 17)
    return _s2_edge(out)


def _block(k, lvl):
    """the rank: its letter, leaned and nib-cut, lit from the bottom to the fill (lvl of FILL_N - 1), the rest of it
    the dark of the halo with its own ink's edge; its name under it; the seal's ticked rule under that, a diamond at its
    end, reaching further the higher the rank"""
    if HUDSTYLE:
        return _s2_block(k, lvl)
    W, H = BLOCK_W, BLOCK_H
    out = np.zeros((H, W, 4), np.uint8)
    u = 2.6
    cov, x0 = _text_cover(RANKS[k], W, H, u, 3.4, right=2, gap=1.2, top=1.0)
    g = RANK_GRAD[k]
    ink = _grad(H, *g) if len(g) == 3 else _grad(H, g[0], g[1])
    top, bot = 1.0, 1.0 + 6 * u + 1.7
    f = 1.0 if k == 6 else lvl / (FILL_N - 1)
    cut = bot - (bot - top) * f
    rows = np.arange(H)[:, None, None]
    dim = np.array(HALO, float) * 0.4 + ink * 0.22
    _set(cov, np.where(rows >= cut, ink, dim), out=out)
    name = RANK_NAMES[k]
    ncov, nx0 = _text_cover(name, W, H, 0.95, 1.4, right=2, gap=0.9, top=20.5)
    _set(ncov, _grad(H, g[0], g[-1]) if k < 6 else _grad(H, WHITE_HOT, (255, 90, 70)), out=out)
    ry = H - 1
    rl = int(max(4, min(nx0, x0) - 3 - 3 * k))
    rule = np.zeros((H, W))
    rule[ry, rl:W - 2] = 1.0
    for x in range(rl + 3, W - 2, 5):
        rule[ry - 1, x] = 0.6
    for dx, dy in ((0, 0), (-1, 0), (-2, 0), (-1, -1)):
        rule[ry + dy, rl + dx - 1] = 1.0
    o2 = np.zeros_like(out)
    _set(rule, (150, 14, 24) if k < 4 else (220, 30, 36), out=o2, thick=0)
    m = (o2[..., 3] > 0) & (out[..., 3] == 0)
    out[m] = o2[m]
    return out


def _cell(kind, stance, ink):
    """one line of the feed: the way's word and his stance's mark, right-aligned, in its ink (paid, spent, critical)"""
    if HUDSTYLE:
        return _s2_cell(kind, stance, ink)
    out = np.zeros((CELL_H, CELL_W, 4), np.uint8)
    text = WAY_WORDS[kind] + " " + FEED_MARK[stance]
    cov, _ = _text_cover(text, CELL_W, CELL_H, 0.95, 1.4, right=1, gap=0.9, top=0.8)
    return _set(cov, _grad(CELL_H, *FEED_GRAD[ink]), out=out)


# ---- ASCENSION M2: THE JUDGMENT -- the run's end, in the same lettering: its labels (and NEW BEST, when the run went
# past the record), and plain numbers (the count's are the combo's: an x, and nothing under two) -------------------
JD_W, JD_H = 200, 26
JN_W, JN_H = 30, 13


def _s2_right(out, text, x_end, y, col, track=2, k=1):
    _hs.thin(out, x_end - _hs.thin_w(text, track) * k + 1, y, text, col, track=track, k=k)


def _s2_centre(out, text, y, col, track=2, k=1):
    _hs.thin(out, (out.shape[1] - _hs.thin_w(text, track) * k) // 2, y, text, col, track=track, k=k)


def _jd_labels(new):
    out = np.zeros((JD_H, JD_W, 4), np.uint8)
    if HUDSTYLE:
        _s2_right(out, "FLOOR", 54, 3, _hs.ASH); _s2_right(out, "COMBO", 164, 3, _hs.ASH)
        if new:
            _s2_centre(out, "NEW BEST", 17, _hs.RED)
            _hs.star(out, (JD_W - _hs.thin_w("NEW BEST")) // 2 - 12, 17, _hs.RED)
        return _s2_edge(out)
    for word, right in (("FLOOR", JD_W - 54), ("COMBO", JD_W - 164)):
        cov, _ = _text_cover(word, JD_W, JD_H, 0.95, 1.4, right=right, gap=0.9, top=2.0)
        _set(cov, _grad(JD_H, (214, 190, 160), (150, 32, 36)), out=out)
    if new:
        cov, _ = _text_cover("NEW BEST", JD_W, JD_H, 0.95, 1.5, right=(JD_W - 64) // 2, gap=1.0, top=16.0)
        _set(cov, _grad(JD_H, WHITE_HOT, (255, 90, 70)), out=out)
    return out


def _jnum(n):
    out = np.zeros((JN_H, JN_W, 4), np.uint8)
    if HUDSTYLE:
        t = str(n)
        _hs.blade(out, JN_W - 1 - _hs.blade_w(t, 8, 1), 1, t, _hs.BONE, 8, 11, gap=1)
        return out
    cov, _ = _text_cover(str(n), JN_W, JN_H, 1.45, 1.9, right=1, gap=0.9, top=1.2)
    return _set(cov, _grad(JN_H, WHITE_HOT, (214, 190, 160)), out=out)


# ---- TND_BIGNUM (the swarm's loop-3; his combo reached 204, his card holds 339, he beat floor 100, and every number
# plate clamped at 99): the judgment's numbers and the combo's count past 99, each value its OWN plate (the glass takes
# four plates a frame, and every screen uses all four, so a number is never two plates). The judgment's 100..BN_JMAX,
# the count's 100..BN_CMAX; the count's are wider than its 28 (three digits and the x need 34), drawn right-aligned
# where the two-digit count stands. Not in images(): the cart moves them into the far memory after the boot, a cell's
# run a frame when the movers are free, so the boot is not one frame longer. The maxima are the CRAM's: 100..499 of
# both (305,600 words) does not fit the ~272k the kinetic cart leaves; floors to 499 and counts to 399 (268,200) do.
BN_LO, BN_JMAX, BN_CMAX = 100, 299, 299          # (polish: 299 each, so the bridges fit beside them)
BN_CW = 34


def _bcount(n):
    if HUDSTYLE:
        return _s2_count(n, BN_CW)
    out = np.zeros((COUNT_H, BN_CW, 4), np.uint8)
    cov, x0 = _text_cover(str(n), BN_CW, COUNT_H, 1.45, 1.9, right=1, gap=0.9, top=0.8)
    xs = _cover(GLYPH["X"], BN_CW, COUNT_H, x0 - 6.2, 0.8, 1.05, 1.1, 1.3)
    _set(xs, OLD_RED, out=out)
    _set(cov, _grad(COUNT_H, WHITE_HOT, (214, 190, 160)), out=out)
    return out


def bignums():
    """(words, jnum_at, count_at): jnum BN_LO..BN_JMAX (JN_W x JN_H each), then count BN_LO..BN_CMAX (BN_CW x COUNT_H)"""
    js = [_to_words(_jnum(n)) for n in range(BN_LO, BN_JMAX + 1)]
    cs = [] if HUDSTYLE else [_to_words(_bcount(n)) for n in range(BN_LO, BN_CMAX + 1)]   # (the style: two plates past 99)
    words = np.concatenate(js + cs).astype(np.int64)
    return words, 0, sum(len(w) for w in js)


# ---- ASCENSION M3: THE MENU over his title film, and the RECORDS (M1's) -- the same lettering ---------------------
MENU_ITEMS = ("THE PALACE", "THE CRUCIBLE", "RECORDS")      # (ASCENSION C1: the Crucible between them)
# M4 (the player, 2026-12-06: "i need a way to reset the record from the main menu"; asked how: a menu item, and a
# confirm): a fourth line, RESET RECORD, and the page that asks. TND_RESET=0: the three lines, as before.
RESET_ON = os.environ.get("TND_RESET") != "0"
if RESET_ON:
    MENU_ITEMS += ("RESET RECORD",)
MN_W, MN_H = 150, 44 + 14 * (len(MENU_ITEMS) - 3)
RC_W, RC_H = JD_W, JD_H


def _menu(sel):
    """the menu's lines, the chosen one lit white-hot with the feed's mark before it, the other in ash"""
    out = np.zeros((MN_H, MN_W, 4), np.uint8)
    for i, word in enumerate(MENU_ITEMS):
        top = 2.0 + 14.0 * i
        on = i == sel
        cov, x0 = _text_cover(word, MN_W, MN_H, 1.15 if on else 1.0, 1.7 if on else 1.4, right=4, gap=1.0, top=top)
        _set(cov, _grad(MN_H, WHITE_HOT, (255, 90, 70)) if on else _grad(MN_H, (128, 112, 112), (70, 58, 62)), out=out)
        if on:
            mk, _ = _text_cover(">", MN_W, MN_H, 1.15, 1.7, right=MN_W - x0 + 3, gap=1.0, top=top)
            _set(mk, OLD_RED, out=out)
    return out


def _rec_labels():
    out = np.zeros((RC_H, RC_W, 4), np.uint8)
    if HUDSTYLE:
        _s2_centre(out, "RECORDS", 2, _hs.BONE, track=3)
        _hs.rule(out, (RC_W - 90) // 2, (RC_W + 90) // 2, 11, _hs.RED)
        _s2_right(out, "FLOOR", 54, 16, _hs.ASH); _s2_right(out, "COMBO", 164, 16, _hs.ASH)
        return _s2_edge(out)
    cov, _ = _text_cover("RECORDS", RC_W, RC_H, 1.0, 1.5, right=(RC_W - 60) // 2, gap=1.0, top=1.0)
    _set(cov, _grad(RC_H, WHITE_HOT, (255, 90, 70)), out=out)
    for word, right in (("FLOOR", RC_W - 54), ("COMBO", RC_W - 164)):
        cov, _ = _text_cover(word, RC_W, RC_H, 0.95, 1.4, right=right, gap=0.9, top=15.0)
        _set(cov, _grad(RC_H, (214, 190, 160), (150, 32, 36)), out=out)
    return out


def _reset_page():
    """LADDER: the page that asks, as the judgment's -- its header, what it does, A and B as blocks"""
    out = np.zeros((JA_H, JA_W, 4), np.uint8)
    _hs.thin(out, 1, 1, "THE FORGE / RESET RECORD", _hs.BONE)
    _hs.rule(out, 1, JA_W - 2, 12, _hs.RED, left_break=False)
    _hs.thin(out, 1, 24, "THE BEST FLOOR RANK AND COMBO", _hs.ASH)
    _hs.thin(out, 1, 36, "ARE NOTHING AGAIN", _hs.ASH)
    _hs.block(out, 1 + 12, 60, 1 + 12 + _hs.thin_w("A  YES") + 22, 15, "A  YES", 1)
    _hs.block(out, 1 + 12, 84, 1 + 12 + _hs.thin_w("B  NO") + 22, 15, "B  NO", 0)
    return _s2_edge(out)


def _reset_ask():
    """the page that asks before the record is unmade"""
    if LADDER:
        return _reset_page()
    out = np.zeros((RC_H, RC_W, 4), np.uint8)
    if HUDSTYLE:
        _s2_centre(out, "RESET THE RECORD", 2, _hs.RED)
        _s2_right(out, "A  YES", 64 + _hs.thin_w("A  YES"), 16, _hs.BONE); _s2_right(out, "B  NO", 160 + _hs.thin_w("B  NO"), 16, _hs.BONE)
        return _s2_edge(out)
    cov, _ = _text_cover("RESET THE RECORD", RC_W, RC_H, 1.0, 1.5, right=(RC_W - 132) // 2, gap=1.0, top=1.0)   # (the font has no question mark)
    _set(cov, _grad(RC_H, WHITE_HOT, (255, 90, 70)), out=out)
    for word, right in (("A  YES", RC_W - 64), ("B  NO", RC_W - 160)):
        cov, _ = _text_cover(word, RC_W, RC_H, 0.95, 1.4, right=right, gap=0.9, top=15.0)
        _set(cov, _grad(RC_H, (214, 190, 160), (150, 32, 36)), out=out)
    return out


# ---- TND_HUDSTYLE: THE TITLE (his "menu b": the logo on the left, slim blocks down the right, one an option) -- three
# plates over his film: his mark; every option's block, unchosen; and the chosen one's block, laid over its own -------
LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "tnd-logo.png")
LOGO_SIZE, LOGO_AT = (208, 130), (-4, 34)                  # (the mark's own 320 x 200 at 0.65; where its corner would be)
MB_PITCH, MB_H, MB_Y, MB_W = 27, 15, 70, 136               # (the blocks: a pitch, a height, the first's top, the plates' width)
# TND_LADDER=1 (the player, 2026-12-10: the full game in layers, "these layers are essentially how the game start menu
# options will be" -- settings at the bottom, the tutorial, the crucible, the palace renamed THE FORGE, and the real game
# on top; asked its names: "THE CITY on top"; the Forge's own menu: ENTER, RECORDS, REPLAY, RESET RECORD, and "the
# records page is the judgement"): THE TITLE IS THE LADDER. Five blocks, what is not built yet shut (ash); the Forge
# opens a menu of its own; the records are the judgment's page. FILL_N 3 for the CRAM.
LADDER = HUDSTYLE and os.environ.get("TND_LADDER") == "1"
SETTINGS = os.environ.get("TND_SETTINGS") == "1"
TUTORIAL = os.environ.get("TND_TUTORIAL") == "1"
MAIN_ITEMS = ("THE CITY", "THE FORGE", "THE CRUCIBLE", "TUTORIAL", "SETTINGS")
MAIN_SHUT = tuple(k for k in (0, 3, 4) if not (k == 3 and TUTORIAL) and not (k == 4 and SETTINGS)
                  and not (k == 0 and os.environ.get("TND_CITY") == "1" and os.environ.get("TND_ARENAS") == "1"))   # (THE CITY: its run)
# TUTORIAL (the player: "above that is the tutorial DMC 5 style where the player gets a list of moves, a description on
# what it is and how it works, and a small window of it used in realtime"; chosen: scripted; of the draft list "looks
# good"): its frame -- black but for a window onto the arena where he does the move himself -- the list, and a move's
# name, buttons and what it does under the window. Stage 1: three moves.
import tutorial as _tut                                    # (the groups, the moves, their words and scripts)
TW_X0, TW_Y0, TW_X1, TW_Y1 = 124, 26, 311, 219             # (the window)
TW_VIEW = True
# (the player: "can the windowed screen be the same screen ratio as gameplay?" -- the machine's view is the play's
#  picture at half size: the window is EXACTLY that, 160 x 144, and what is in it is what the glass shows in play)
TW_X1, TW_Y1 = TW_X0 + 159, TW_Y0 + 143
TP_W, TP_H = TW_X0, TW_Y1 + 1                              # (a list's panel: the page's left, down to the foot)
TL_ROW0, TL_PITCH = 40, 16
TDS_W, TDS_H, TDS_AT = 192, 40, (126, TW_Y1 + 9)
# SETTINGS' pages (the player: "yes for settings, but also it makes sense to have some dev options there too for us as
# needed"): on black -- the header over the rule, a line a setting, a track of eight cells after each (the compositor
# fills it to the value), the cursor his star
ST_AT, ST_ROW0, ST_PITCH, ST_TRK = (16, 16), 40, 22, 172
ST_LINES = ("MUSIC", "ROOM LIGHT", "SLOW LIGHT", "DEV OPTIONS")
TUNEPAUSE = os.environ.get("TND_TUNEPAUSE") == "1"
DV_LINES = ("INPUTS", "NO DAMAGE") + (("TUNER",) if TUNEPAUSE else ())
# TUNEPAUSE: the knobs the palace reads (gen_tnd checks it), named and told -- the pause's TUNE page
TUNE_KNOBS = (("knock", "KNOCK", "HOW FAR A BLOW SENDS A BODY"), ("lift", "LIFT", "HOW HIGH A LAUNCHER THROWS ONE"),
              ("stun", "STUN", "HOW LONG A BLOW HOLDS ONE"), ("hstop", "HITSTOP", "THE WORLD STOPPED ON A BLOW"),
              ("slide", "SLIDE", "WHAT A SLIDING BODY KEEPS A FRAME"), ("egrav", "BODY FALL", "HOW FAST A BODY FALLS"),
              ("pivot", "PIVOT", "HIS TURN INTO A BLOW A FRAME"), ("lunge", "LUNGE", "HOW FAR A STRIKE CARRIES HIM"),
              ("keep", "KEEP", "FRAMES THE STRING STANDS AFTER A BLOW"), ("hold", "HOLD", "FRAMES HELD BEFORE TIME SLOWS"),
              ("slow", "SLOW TIME", "SLOWED TIME RUNS ONE FRAME IN THIS MANY"), ("dodge", "DODGE", "THE DODGE A FRAME"),
              ("jump", "JUMP", "THE JUMP"), ("carry", "CARRY", "THE RUN SPEED THE BOXER STEP KEEPS"),
              ("plant", "PLANT", "THE TANK SPEED KEPT A FRAME OUT OF THE RUN"))
TN_AT, TN_ROW0, TN_PITCH, TN_W, TN_H = (16, 12), 32, 12, 196, 216
TD_W, TD_H, TD_AT = 288, 9, (16, 228)
ST_W, ST_H = 256, 104
FORGE_ITEMS, FORGE_SHUT = ("ENTER", "RECORDS", "REPLAY", "RESET RECORD"), ((2,) if os.environ.get("TND_REPLAY") != "1" else ())
# CITYSAVE (the player, 2026-12-18: "resident evil style we need saves and when you die you go to the start menu"): THE CITY
# opens its own when the card holds a save -- CONTINUE (from the last save point) and NEW GAME
CITYSAVE = os.environ.get("TND_CITYSAVE") == "1"
CITY_ITEMS = ("CONTINUE", "NEW GAME")
if LADDER:
    MB_W, FILL_N = 128, 3
if HUDSTYLE and os.environ.get("TND_HUDPACK") == "1":     # (HUDPACK: the plates packed, the CRAM back -- the letter's six steps again)
    FILL_N = 6
MS_W = MB_W


def _mb_all(items=None, shut=()):
    items = MENU_ITEMS if items is None else items
    out = np.zeros((MB_PITCH * (len(items) - 1) + MB_H, MB_W, 4), np.uint8)
    out[:, 4] = _hs.BONE + (255,)
    out[::2, 4, 3] = 0                                     # (the rule down their left, dotted)
    for i, word in enumerate(items):
        w = _hs.thin_w(word) + 22
        y = i * MB_PITCH
        _hs.block(out, MB_W - w, y, MB_W - 1, MB_H, word, 2 if i in shut else 0)
        out[y + MB_H // 2, 5:MB_W - w - 2] = (_hs.ASH if i in shut else _hs.BONE) + (255,)
    return out


def _mb_sel(i, items=None, shut=()):
    items = MENU_ITEMS if items is None else items
    out = np.zeros((MB_H, MS_W, 4), np.uint8)
    word = items[i]
    w = _hs.thin_w(word) + 22 + 10                         # (the chosen one steps out, toward the mark)
    if i in shut:                                          # (shut: his star before it, and it stays ash)
        _hs.block(out, MS_W - w, 0, MS_W - 1, MB_H, word, 2)
        _hs.star(out, MS_W - w - 11, (MB_H - 7) // 2, _hs.ASH)
        return out
    _hs.block(out, MS_W - w, 0, MS_W - 1, MB_H, word, 1)
    out[MB_H // 2, 5:MS_W - w - 13] = _hs.RED + (255,)
    return out


# ---- TND_HUDSTYLE: THE PAUSE AND THE JUDGMENT AS PAGES (the player: "i wanted the pause menu and judgment like to have
# on your proposed. not just changes to the already score and oause menus") -- on black (nothing of the world is listed):
# the pause -- his mark small, PAUSED over the broken rule, FLOOR and COMBO as a table's rows, and the three blocks on
# the right; the judgment -- THE PALACE / JUDGMENT over the rule, the rank's block under it, NEW BEST beside, FLOOR and
# COMBO as rows. Four plates each: the art, the blocks or the rank, two numbers. -------------------------------------
CITYBAR = False                                            # (gen_tnd sets it: TND_SECTORMAP's bar)
PA_W, PA_H, PA_AT = 132, 134, (8, 8)                       # (the pause's art, and where)
PA_ROWS = ((106, "FLOOR"), (122, "COMBO"))
PS_W, PS_H, PS_AT, PS_PITCH = 96, 69, (224, 100), 27       # (its blocks)
JA_W, JA_H, JA_AT = 208, 112, (12, 12)                     # (the judgment's art)
JA_ROWS = ((84, "FLOOR"), (100, "COMBO"))
JA_NUM_X = 190                                             # (a row's number ends here, in the art)


def _rows(out, rows, x1):
    for y, word in rows:
        _hs.thin(out, 1, y, word, _hs.ASH)
        out[y + 10, 1:x1 + 1:2] = _hs.ASH + (255,)


def _pz_art():
    out = np.zeros((PA_H, PA_W, 4), np.uint8)
    lg, _, _ = _hs.logo(LOGO_PATH, 112, 70)
    out[0:lg.shape[0], 0:lg.shape[1]] = lg
    _hs.thin(out, 1, 84, "PAUSED", _hs.BONE, track=3)
    _hs.rule(out, 1, PA_W - 2, 96, _hs.RED, left_break=False)
    _rows(out, PA_ROWS, PA_W - 6)
    return _s2_edge(out)


def _pz_sel(sel, items=None):
    items = PAUSE_ITEMS if items is None else items
    out = np.zeros((PS_PITCH * (len(items) - 1) + 15, PS_W, 4), np.uint8)
    for i, word in enumerate(items):
        w = _hs.thin_w(word) + 22 + (10 if i == sel else 0)
        _hs.block(out, PS_W - w, i * PS_PITCH, PS_W - 1, 15, word, 1 if i == sel else 0)
    return _s2_edge(out)


CB_W, CB_H, CB_AT = 300, 17, (10, 5)                       # (the city's pause: its bar across the top, and where)
CB_ITEMS, CB_OPTS = ("MAP", "OPTIONS", "EXIT"), ("RETRY", "LEAVE")


def _cbar(items, sel):
    """the city's pause bar (the player, 2026-12-16: "place the options at the top, it should be map options and exit")"""
    out = np.zeros((CB_H, CB_W, 4), np.uint8)
    x = 14
    for i, word in enumerate(items):
        w = _hs.thin_w(word) + 22
        _hs.block(out, x, 1, x + w - 1, 15, word, 1 if i == sel else 0)
        x += w + 28
    return _s2_edge(out)


def _jd_art(new, head=None):
    out = np.zeros((JA_H, JA_W, 4), np.uint8)
    _hs.thin(out, 1, 1, head or ("THE FORGE / JUDGMENT" if LADDER else "THE PALACE / JUDGMENT"), _hs.BONE)
    _hs.rule(out, 1, JA_W - 2, 12, _hs.RED, left_break=False)
    if new:
        _hs.star(out, 142, 44, _hs.RED)
        _hs.thin(out, 154, 44, "NEW BEST", _hs.RED)
    _rows(out, JA_ROWS, JA_NUM_X)
    return _s2_edge(out)


def _st_page(head, lines, tracks):
    out = np.zeros((ST_H, ST_W, 4), np.uint8)
    _hs.thin(out, 0, 0, head, _hs.BONE)
    _hs.rule(out, 0, ST_W - 2, 11, _hs.RED, left_break=False)
    for i, word in enumerate(lines):
        y = ST_ROW0 - ST_AT[1] + i * ST_PITCH
        _hs.thin(out, 14, y, word, _hs.BONE)
        if tracks[i]:
            for c in range(tracks[i]):
                x0 = ST_TRK - ST_AT[0] + c * 12
                out[y - 1, x0:x0 + 10] = _hs.ASH + (255,); out[y + 7, x0:x0 + 10] = _hs.ASH + (255,)
                out[y - 1:y + 8, x0] = _hs.ASH + (255,); out[y - 1:y + 8, x0 + 9] = _hs.ASH + (255,)
        else:
            _hs.thin(out, ST_TRK - ST_AT[0], y, ">", _hs.RED)
    return _s2_edge(out)


def _tn_page():
    out = np.zeros((TN_H, TN_W, 4), np.uint8)
    _hs.thin(out, 0, 0, "PAUSED / TUNE", _hs.BONE)
    _hs.rule(out, 0, TN_W - 2, 11, _hs.RED, left_break=False)
    for i, (_, name, _) in enumerate(TUNE_KNOBS):
        _hs.thin(out, 14, TN_ROW0 - TN_AT[1] + i * TN_PITCH, name, _hs.BONE)
    _hs.thin(out, 150, TN_ROW0 - TN_AT[1], "STEPS", _hs.ASH)
    _hs.thin(out, 14, TN_H - 9, "LEFT RIGHT TURN   B BACK", _hs.ASH, track=1)
    return _s2_edge(out)


def _tn_desc(k):
    out = np.zeros((TD_H, TD_W, 4), np.uint8)
    _hs.thin(out, 0, 1, TUNE_KNOBS[k][2], _hs.ASH, track=1)
    return _s2_edge(out)


def _tut_panel(i):
    """a list's panel: 0 the groups, g + 1 group g's moves; black, its heading, the window's left edge"""
    out = np.zeros((TP_H, TP_W, 4), np.uint8)
    out[...] = _hs.INK + (255,)
    out[TW_Y0 - 1:, TW_X0 - 1] = _hs.ASH + (255,)
    out[TW_Y0 - 1, TW_X0 - 4:TW_X0] = _hs.RED + (255,)
    head, rows = ("TUTORIAL", [g for g, _ in _tut.GROUPS]) if i == 0 else (_tut.GROUPS[i - 1][0], [m[0] for m in _tut.GROUPS[i - 1][1]])
    _hs.thin(out, 8, 8, head, _hs.BONE)
    _hs.rule(out, 8, 112, 19, _hs.RED, left_break=False)
    assert TL_ROW0 + len(rows) * TL_PITCH <= TP_H, f"{head}: {len(rows)} lines do not fit the panel"
    for r, name in enumerate(rows):
        assert 20 + _hs.thin_w(name, 1) <= TW_X0 - 3, f"'{name}' is wider than the list"
        _hs.thin(out, 20, TL_ROW0 + r * TL_PITCH, name, _hs.BONE, track=1)
    return out


def _tut_bottom():
    """the page's foot, the glass's width: black, the window's bottom edge, the keys"""
    out = np.zeros((288 - TP_H, 320, 4), np.uint8)
    out[...] = _hs.INK + (255,)
    out[0, TW_X0 - 1:TW_X1 + 2] = _hs.ASH + (255,)
    out[0, TW_X0 - 4:TW_X0] = _hs.RED + (255,); out[0, TW_X1 + 1:TW_X1 + 5] = _hs.RED + (255,)
    _hs.thin(out, 8, 288 - TP_H - 28, "UP DOWN CHOOSE", _hs.ASH, track=1)
    _hs.thin(out, 8, 288 - TP_H - 18, "A OPEN   B BACK", _hs.ASH, track=1)
    return out


def _tut_desc(d):
    out = np.zeros((TDS_H, TDS_W, 4), np.uint8)
    name, keys, what = _tut.flat()[d]
    for s_ in (name, keys):
        assert _hs.thin_w(s_) <= TDS_W, f"'{s_}' is wider than the move's lines"
    assert _hs.thin_w(what, 1) <= TDS_W, f"'{what}' is wider than the move's lines"
    _hs.thin(out, 0, 1, name, _hs.BONE)
    _hs.thin(out, 0, 14, keys, _hs.RED)
    _hs.thin(out, 0, 28, what, _hs.ASH, track=1)
    return _s2_edge(out)


CRUVIEW = os.environ.get("TND_CRUVIEW") == "1"
CW_X0, CW_Y0 = 152, 26                                     # (CRUVIEW: the page's window, the glass at half size)
CS_AT = (18, 44)                                           # (...and its lines)


def _cru_frame():
    """the Crucible's page: black, its heading, the lines' names, the keys; CLEAR where the window is"""
    out = np.zeros((288, 320, 4), np.uint8)
    out[...] = _hs.INK + (255,)
    out[CW_Y0:CW_Y0 + 144, CW_X0:CW_X0 + 160] = 0
    for y in (CW_Y0 - 1, CW_Y0 + 144):
        out[y, CW_X0 - 1:CW_X0 + 161] = _hs.ASH + (255,)
        out[y, CW_X0 - 4:CW_X0] = _hs.RED + (255,); out[y, CW_X0 + 160:CW_X0 + 164] = _hs.RED + (255,)
    for x in (CW_X0 - 1, CW_X0 + 160):
        out[CW_Y0 - 1:CW_Y0 + 145, x] = _hs.ASH + (255,)
    _hs.thin(out, 8, 8, "THE CRUCIBLE", _hs.BONE)
    _hs.rule(out, 8, 140, 19, _hs.RED, left_break=False)
    for i, word in enumerate(SETUP_LINES):
        _hs.thin(out, CS_AT[0] + 2, CS_AT[1] + 2 + SL_ROW * i, word, _hs.ASH, track=1)
    _hs.thin(out, CW_X0, CW_Y0 + 154, "THE ARENA AS SET", _hs.ASH, track=1)
    _hs.thin(out, 8, 260, "UP DOWN A LINE", _hs.ASH, track=1)
    _hs.thin(out, 8, 270, "LEFT RIGHT ITS VALUE", _hs.ASH, track=1)
    _hs.thin(out, 8, 280, "A BEGIN   B BACK", _hs.ASH, track=1)
    return out


def _st_mark():
    out = np.zeros((9, 9, 4), np.uint8)
    _hs.star(out, 1, 1, _hs.BONE)
    return out


EXTRA = []                                                  # (the generator's own images: (name, RGBA), laid last)


def images():
    parts, layout, at = [], {}, 0

    def add(name, arr):
        nonlocal at
        w = _to_words(arr)
        layout[name] = (at, arr.shape[1], arr.shape[0])
        parts.append(w)
        at += len(w)
    for k in range(len(RANKS)):
        for lvl in range(FILL_N):
            add(f"rank{k}_{lvl}", _block(k, lvl))
    # (ASCENSION H1, the player: "drop the heart rate monitor, the health bar is enough": its traces are not loaded)
    for n in range(100):
        add(f"count{n}", _count(n))
    for k in range(2):                                     # (M2: the judgment)
        add(f"jd_labels{k}", _jd_art(k) if HUDSTYLE else _jd_labels(k))
    for n in range(100):
        add(f"jnum{n}", _jnum(n))
    if HUDSTYLE:
        lg, lx, ly = _hs.logo(LOGO_PATH, *LOGO_SIZE)
        layout["logo_at"] = (LOGO_AT[0] + lx, LOGO_AT[1] + ly)
        # (on the Pocket its rule "some times flickers": the mark's plate ran 18 pixels under the blocks' -- cut to end
        #  where theirs begins, so no two plates of the title share a pixel but the chosen block and its own line)
        lg = lg[:, :max(1, 320 - MB_W - layout["logo_at"][0])]
        add("logo", lg)
        for d in range(10):
            add(f"unit{d}", _unit(d))
        for k in range(len(RANKS)):
            add(f"best{k}", _best(k))
        if LADDER:
            add("menu_all", _mb_all(MAIN_ITEMS, MAIN_SHUT))
            for k in range(len(MAIN_ITEMS)):
                add(f"msel{k}", _mb_sel(k, MAIN_ITEMS, MAIN_SHUT))
            add("forge_all", _mb_all(FORGE_ITEMS, FORGE_SHUT))
            for k in range(len(FORGE_ITEMS)):
                add(f"fsel{k}", _mb_sel(k, FORGE_ITEMS, FORGE_SHUT))
            if CITYSAVE:
                add("city_all", _mb_all(CITY_ITEMS))
                for k in range(len(CITY_ITEMS)):
                    add(f"csel{k}", _mb_sel(k, CITY_ITEMS))
            add("rec_art", _jd_art(0, "THE FORGE / RECORDS"))
            if SETTINGS:
                add("st_page", _st_page("SETTINGS", ST_LINES, (8, 8, 8, 0)))
                add("dv_page", _st_page("SETTINGS / DEV", DV_LINES, (1,) * len(DV_LINES)))
                add("st_mark", _st_mark())
        else:
            add("menu_all", _mb_all())
            for k in range(len(MENU_ITEMS)):
                add(f"msel{k}", _mb_sel(k))
    else:
        for k in range(len(MENU_ITEMS)):                   # (M3: the menu, and the records' labels)
            add(f"menu{k}", _menu(k))
    if not LADDER:
        add("rec_labels", _rec_labels())
    if RESET_ON:
        add("reset_ask", _reset_ask())                     # (M4)
    add("setup_labels", _setup_labels())                   # (C3: the Crucible's setup)
    for k in range(len(SETUP_VALUES)):
        add(f"sv{k}", _setup_value(k))
    add("setup_mark", _setup_mark())
    if HUDSTYLE:
        add("pz_art", _pz_art())
    if HUDSTYLE and CITYBAR:
        for k in range(3):
            add(f"cbar{k}", _cbar(CB_ITEMS, k))
        for k in range(2):
            add(f"cbar{3 + k}", _cbar(CB_OPTS, k))
    for k in range(len(PAUSE_ITEMS)):                      # (P1: the pause)
        add(f"pause{k}", _pz_sel(k) if HUDSTYLE else _pause(k))
    if TUNEPAUSE or TUTORIAL:                              # (TUNEPAUSE: the pause with TUNE, and its page)
        if "st_mark" not in layout:
            add("st_mark", _st_mark())
    if TUNEPAUSE:
        if "st_mark" not in layout:
            add("st_mark", _st_mark())
        for k in range(4):
            add(f"pauset{k}", _pz_sel(k, PAUSE_ITEMS + ("TUNE",)))
        add("tn_page", _tn_page())
        for k in range(len(TUNE_KNOBS)):
            add(f"tnd{k}", _tn_desc(k))
    if TUTORIAL:
        # (TUTORIAL: its panels, its foot and each move's lines -- LAST, from a run's boundary ("tut_split"): they are
        #  laid in a far region of their own, the first one's being full to the best film's)
        pad = -at % 4096
        parts.append(np.zeros(pad, np.int64)); at += pad
        layout["tut_split"] = (at, 0, 0)
        for i in range(len(_tut.GROUPS) + 1):
            add(f"tutp{i}", _tut_panel(i))
        add("tut_bottom", _tut_bottom())
        for d in range(len(_tut.flat())):
            add(f"tutd{d}", _tut_desc(d))
        if CRUVIEW:
            add("cru_frame", _cru_frame())
    for name, arr in EXTRA:
        add(name, arr)
    words = np.concatenate(parts).astype(np.int64)
    return words, layout


# ---- ASCENSION C2: THE CRUCIBLE SHOWS WHAT HE PRESSED (the player: "show what key presses you made, look at how DMC5
# does it" -- the Void's input display): a line a button, in the feed's lettering, the pad's own order ---------------
INPUT_WORDS = ("UP", "DOWN", "LEFT", "RIGHT", "A", "B", "X", "Y", "L", "R", "START", "SELECT")
IN_W, IN_H = 44, 9
IN_SHOW = 8                                                # the column shows the last eight


def _input(k):
    out = np.zeros((IN_H, IN_W, 4), np.uint8)
    if HUDSTYLE:
        _hs.thin(out, 2, 1, INPUT_WORDS[k], _hs.BONE if k >= 4 else _hs.ASH, track=1)
        return _s2_edge(out)
    text = INPUT_WORDS[k]
    adv = 4 * 0.95 + 1.4 * 0.9 + 0.9
    cov, _ = _text_cover(text, IN_W, IN_H, 0.95, 1.4, right=IN_W - 2 - len(text) * adv, gap=0.9, top=0.8)
    face = k >= 4                                          # (the buttons hot, the directions ash)
    return _set(cov, _grad(IN_H, WHITE_HOT, (255, 120, 90)) if face else _grad(IN_H, (190, 176, 170), (110, 96, 98)), out=out)


def inputs():
    """the input column's lines: one a pad bit"""
    return np.concatenate([_to_words(_input(k)) for k in range(len(INPUT_WORDS))]).astype(np.int64), IN_W, IN_H


# ---- ASCENSION C3: THE CRUCIBLE'S SETUP (the player: "a way of selecting which enemies, their behavior ... look at how
# DMC5 does it" -- the Void's settings): its lines' names, one image; each line's value a cell, laid in a column in the
# far memory as it is changed; a mark for the line he is on ------------------------------------------------------------
SETUP_LINES = ("FLOOR", "PAWNS", "COMMON", "ELITE", "TYRANT", "THEY", "THEIR LIFE", "INPUTS")
SETUP_VALUES = ("0", "1", "2", "3", "4", "OFF", "ON", "FIGHT", "STAND", "MORTAL", "ENDLESS")
SETUP_BASE = (0, 0, 5, 5, 5, 7, 9, 5)                      # a line's first value cell (the floor's is a number's plate)
SETUP_MAX = (99, 4, 1, 1, 1, 1, 1, 1)
SL_ROW = 12
SL_W, SL_H = 74, SL_ROW * len(SETUP_LINES)
SV_W, SV_H = 50, SL_ROW
SM_W, SM_H = 8, SL_ROW
_SADV = 4 * 0.95 + 1.4 * 0.9 + 0.9


def _left(text, W, H, top, pad=2):
    return _text_cover(text, W, H, 0.95, 1.4, right=W - pad - len(text) * _SADV, gap=0.9, top=top)[0]


def _setup_labels():
    out = np.zeros((SL_H, SL_W, 4), np.uint8)
    if HUDSTYLE:
        for i, word in enumerate(SETUP_LINES):
            _hs.thin(out, 2, 2 + SL_ROW * i, word, _hs.ASH, track=1)
        return _s2_edge(out)
    for i, word in enumerate(SETUP_LINES):
        _set(_left(word, SL_W, SL_H, 2.0 + SL_ROW * i), _grad(SL_H, (190, 176, 170), (120, 104, 106)), out=out)
    return out


def _setup_value(k):
    out = np.zeros((SV_H, SV_W, 4), np.uint8)
    if HUDSTYLE:
        _hs.thin(out, 2, 2, SETUP_VALUES[k], _hs.BONE, track=1)
        return _s2_edge(out)
    return _set(_left(SETUP_VALUES[k], SV_W, SV_H, 2.0), _grad(SV_H, WHITE_HOT, (255, 120, 90)), out=out)


def _setup_mark():
    out = np.zeros((SM_H, SM_W, 4), np.uint8)
    if HUDSTYLE:
        _hs.thin(out, 1, 2, ">", _hs.RED)
        return out
    return _set(_left(">", SM_W, SM_H, 2.0, pad=1), _grad(SM_H, WHITE_HOT, (255, 60, 50)), out=out)


# ---- ASCENSION P1: THE PAUSE, in the HUD's lettering (the player: "can you revamp the pause menu as well") -- PAUSED
# over the seal's rule, its three lines as the menu's are: the chosen one white-hot with the mark, the others ash ----
PAUSE_ITEMS = ("RESUME", "RETRY", "LEAVE")           # (the lettering has no Q)
PZ_W, PZ_H = 124, 70


def _pause(sel):
    out = np.zeros((PZ_H, PZ_W, 4), np.uint8)
    if HUDSTYLE:
        _s2_centre(out, "PAUSED", 1, _hs.BONE, track=3, k=2)
        _hs.rule(out, 8, PZ_W - 9, 19, _hs.RED)
        for i, word in enumerate(PAUSE_ITEMS):
            w = _hs.thin_w(word) + 22
            _hs.block(out, (PZ_W - w) // 2 + 6, 25 + 15 * i, (PZ_W + w) // 2 + 5, 13, word, 1 if i == sel else 0)
        return _s2_edge(out)
    u = 1.9
    adv = 4 * u + 2.6 * 0.9 + 1.2
    cov, x0 = _text_cover("PAUSED", PZ_W, PZ_H, u, 2.6, right=(PZ_W - 6 * adv) / 2, gap=1.2, top=1.0)
    _set(cov, _grad(24, WHITE_HOT, (255, 190, 150), (230, 20, 30)) if False else _grad(PZ_H, (255, 200, 170), OLD_RED), out=out)
    rule = np.zeros((PZ_H, PZ_W))
    rule[19, 8:PZ_W - 8] = 1.0
    for x in range(11, PZ_W - 8, 5):
        rule[18, x] = 0.6
    o2 = np.zeros_like(out)
    _set(rule, (220, 30, 36), out=o2, thick=0)
    m = (o2[..., 3] > 0) & (out[..., 3] == 0)
    out[m] = o2[m]
    for i, word in enumerate(PAUSE_ITEMS):
        top = 25.0 + 14.0 * i
        on = i == sel
        uu, nib = (1.15, 1.7) if on else (1.0, 1.4)
        a2 = 4 * uu + nib * 0.9 + 1.0
        cov, x0 = _text_cover(word, PZ_W, PZ_H, uu, nib, right=(PZ_W - len(word) * a2) / 2, gap=1.0, top=top)
        _set(cov, _grad(PZ_H, WHITE_HOT, (255, 90, 70)) if on else _grad(PZ_H, (128, 112, 112), (70, 58, 62)), out=out)
        if on:
            mk, _ = _text_cover(">", PZ_W, PZ_H, 1.15, 1.7, right=PZ_W - x0 + 3, gap=1.0, top=top)
            _set(mk, OLD_RED, out=out)
    return out


def cells():
    """the feed's lines: index (ink * 3 + stance) * CELL_N + kind"""
    if HUDSTYLE:                                           # (no stance's mark: index ink * CELL_N + kind)
        out = [_to_words(_cell(kind, 0, ink)) for ink in range(FEED_INKS) for kind in range(CELL_N)]
        return np.concatenate(out).astype(np.int64), CELL_W, CELL_H
    out = [_to_words(_cell(kind, st, ink)) for ink in range(FEED_INKS) for st in range(3) for kind in range(CELL_N)]
    return np.concatenate(out).astype(np.int64), CELL_W, CELL_H


if __name__ == "__main__":                                    # (a look: python3 games/tnd/hud_plates.py out.png)
    import sys
    W, H = 3 * (BLOCK_W + 4), 7 * (BLOCK_H + 2) + 20 * (CELL_H + 1)
    sheet = np.zeros((H, W, 3), np.uint8); sheet[...] = (52, 40, 44)

    def put(y, x, t):
        a = t[..., 3] > 0
        sheet[y:y + t.shape[0], x:x + t.shape[1]][a] = t[..., :3][a]
    for k in range(7):
        for j, lvl in enumerate((0, 2, 5)):
            put(k * (BLOCK_H + 2), j * (BLOCK_W + 4), _block(k, lvl))
    y0 = 7 * (BLOCK_H + 2)
    for kd in range(CELL_N):
        for ink in range(3):
            put(y0 + kd * (CELL_H + 1), ink * (CELL_W + 4), _cell(kd, kd % 3, ink))
    for i, n in enumerate((2, 12, 47, 99)):
        put(y0 + i * 12, 220, _count(n))
    for i, (rgb, (b, a)) in enumerate(zip(CONDS, ((1, 1.0), (2, 0.85), (2, 0.6)))):
        put(y0 + 60 + i * 16, 210, _ecg(rgb, b, a)[:, :ECG_WIN + 60])
    Image.fromarray(sheet).resize((W * 3, H * 3), Image.NEAREST).save(sys.argv[1])
    words, layout = images()
    cw, _, _ = cells()
    print(len(words), "words;", len(cw), "cell words")
