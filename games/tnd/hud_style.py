"""TEAR NOT DEMON: the lettering of his logo (the player, 2026-12-10: his own mark, T and D in bone, the N red in a
reticle; "do you think you can use this as inspiration on how all our fonts and menus and huds should be?"; of the
sheets: "hud a, menu b, yes and make the rank letters more angular"; "a bit more angular try to match the style of the
logo as close as you can"; of the last sheet: "looks good").

Two hands. THIN: capitals and digits, 5 x 7, one-pixel strokes, tracked wide -- his TEAR NOT DEMON. BLADE: the rank
letters and the block digits in the grammar of his T, N, D -- strokes a third of the width, stems cut to a blade's
point, bars' ends slanted, a bar overhanging its stem as a wedge, one long diagonal on the D, triangular counters; a
24 x 30 box, stroke 7. Two inks, bone and one red; ash for what is spent. games/tnd/hud_plates.py bakes with these when
TND_HUDSTYLE=1."""
import numpy as np
from PIL import Image, ImageDraw

BONE, RED, ASH, INK = (255, 245, 238), (255, 53, 45), (150, 138, 134), (10, 8, 10)
G = {  # the thin capitals, 5 x 7, one-pixel strokes, squared like TEAR NOT DEMON
"A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
"C": ".####|#....|#....|#....|#....|#....|.####", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
"E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
"G": ".####|#....|#....|#..##|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
"I": "#####|..#..|..#..|..#..|..#..|..#..|#####", "J": "..###|....#|....#|....#|....#|#...#|.###.",
"K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
"M": "#...#|##.##|#.#.#|#...#|#...#|#...#|#...#", "N": "#...#|##..#|#.#.#|#.#.#|#.#.#|#..##|#...#",
"O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
"Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
"S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
"U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|.#.#.|.#.#.|..#..",
"W": "#...#|#...#|#...#|#...#|#.#.#|##.##|#...#", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
"Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
"0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
"2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
"4": "#...#|#...#|#...#|#####|....#|....#|....#", "5": "#####|#....|#....|####.|....#|....#|####.",
"6": ".###.|#....|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|..#..|..#..|..#..",
"8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|....#|.###.",
" ": ".....|.....|.....|.....|.....|.....|.....", ".": ".....|.....|.....|.....|.....|.....|..#..",
":": ".....|..#..|.....|.....|.....|..#..|.....", "-": ".....|.....|.....|.###.|.....|.....|.....",
"/": "....#|....#|...#.|..#..|.#...|#....|#....", "%": "#...#|#..#.|...#.|..#..|.#...|.#..#|#...#",
">": "#....|.#...|..#..|...#.|..#..|.#...|#....",
}
G["|"] = "..#..|..#..|..#..|..#..|..#..|..#..|..#.."
G["^"] = "..#..|.#.#.|#...#|.....|.....|.....|....."


def bits(ch):
    return np.array([[c == "#" for c in r] for r in G.get(ch, G[" "]).split("|")], bool)


def thin_w(s, track=2):
    return len(s) * (5 + track) - track


def thin(out, x, y, s, col, track=2, k=1):
    """the thin capitals into an RGBA array (alpha 255 where inked), top-left at (x, y); k pixels a cell"""
    H, W = out.shape[:2]
    for ch in s:
        b = bits(ch)
        for j, i in zip(*np.nonzero(b)):
            y0, x0 = y + j * k, x + i * k
            out[max(0, y0):max(0, min(H, y0 + k)), max(0, x0):max(0, min(W, x0 + k))] = tuple(col) + (255,)
        x += (5 + track) * k
    return x


STAR = ("...#...", "...#...", "..###..", "#######", "..###..", "...#...", "...#...")


def star(out, x, y, col):
    for j, r in enumerate(STAR):
        for i, c in enumerate(r):
            if c == "#" and 0 <= y + j < out.shape[0] and 0 <= x + i < out.shape[1]:
                out[y + j, x + i] = tuple(col) + (255,)


def block(out, x0, y, x1, h, text, state, track=2):
    """a slim block (his: "slim blocks towards the right side ... with each option"): its leading edge slanted; state 1
    chosen (red, the words in ink, the star before it), 0 an option (dark, a bone line round it), 2 shut (ash)"""
    c = {1: RED, 0: BONE, 2: ASH}[state]
    for j in range(h):
        xa = x0 + (h - 1 - j) * 5 // max(1, h - 1)
        out[y + j, xa:x1 + 1] = (RED if state == 1 else INK) + (255,)
        if state != 1:
            out[y + j, xa] = c + (255,)
            if j in (0, h - 1):
                out[y + j, xa:x1 + 1] = c + (255,)
    thin(out, x0 + 10, y + (h - 7) // 2, text, INK if state == 1 else c, track=track)
    if state == 1:
        star(out, x0 - 11, y + (h - 7) // 2, BONE)


def logo(path, w, h, edge=(16, 6, 8)):
    """his mark at w x h: what is more than 43% there, its own colour; a dark pixel round it; cut to what is drawn"""
    im = Image.open(path).convert("RGBA").resize((w, h), Image.LANCZOS)
    a = np.array(im)
    on = a[..., 3] >= 110
    # (on the Pocket: "the red line right under TND on the start menu looks like its incomplete" -- the blade's foot
    #  fades out in his file, and under the cut it was left as its dark edge alone: red is kept down to 14% there)
    foot = np.arange(h)[:, None] >= int(0.84 * h)          # (below the long rule only: elsewhere it would fatten every line)
    on |= foot & (a[..., 3] >= 36) & (a[..., 0] > 180) & (a[..., 1] < 110)
    out = np.zeros_like(a)
    out[on] = a[on]; out[on, 3] = 255
    n = np.zeros_like(on)
    n[1:] |= on[:-1]; n[:-1] |= on[1:]; n[:, 1:] |= on[:, :-1]; n[:, :-1] |= on[:, 1:]
    out[n & ~on] = tuple(edge) + (255,)
    ys, xs = np.nonzero(out[..., 3] > 0)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()), int(ys.min())


f180 = lambda pts: [(24 - x, 30 - y) for x, y in pts]
B_ = {
"D": ([(0, 0), (15, 0), (24, 9), (24, 15), (13, 24), (11, 24), (4, 30), (4, 4)], [[(11, 7), (13, 7), (17, 11), (17, 13), (11, 19)]]),
"C": ([(7, 0), (24, 0), (19, 7), (9, 7), (7, 9), (7, 21), (9, 23), (19, 23), (24, 30), (7, 30), (0, 23), (0, 7)], []),
"B": ([(0, 0), (15, 0), (22, 7), (22, 11), (19, 14.5), (24, 19.5), (24, 23), (17, 30), (4, 30), (4, 4)],
      [[(11, 7), (13, 7), (15, 9), (15, 10), (13, 12), (11, 12)], [(11, 18), (15, 18), (17, 20), (17, 21), (15, 23), (11, 23)]]),
"A": ([(8, 0), (16, 0), (24, 10), (24, 30), (17, 24), (17, 22), (7, 22), (7, 24), (0, 30), (0, 10)], [[(11, 7), (13, 7), (17, 12), (17, 16), (7, 16), (7, 12)]]),
"S": ([(7, 0), (24, 0), (19, 7), (9, 7), (7, 9), (7, 10), (9, 11.5), (18, 11.5), (24, 17.5), (24, 23), (17, 30), (0, 30), (5, 23), (15, 23),
       (17, 21), (17, 20), (15, 18.5), (6, 18.5), (0, 12.5), (0, 7)], []),
"0": ([(7, 0), (17, 0), (24, 7), (24, 23), (17, 30), (7, 30), (0, 23), (0, 7)], [[(9, 7), (15, 7), (17, 9), (17, 21), (15, 23), (9, 23), (7, 21), (7, 9)]]),
"1": ([(9, 0), (16, 0), (16, 30), (9, 23), (9, 10), (2, 10), (2, 7)], []),
"2": ([(5, 0), (17, 0), (24, 7), (24, 13), (14, 23), (24, 23), (19, 30), (0, 30), (0, 24), (17, 10), (17, 9), (15, 7), (0, 7)], []),
"3": ([(0, 0), (17, 0), (24, 7), (24, 11), (20.5, 15), (24, 19), (24, 23), (17, 30), (0, 30), (5, 23), (15, 23), (17, 21), (17, 20), (15, 18.5),
       (7, 18.5), (7, 11.5), (15, 11.5), (17, 10), (17, 9), (15, 7), (5, 7)], []),
"4": ([(0, 0), (7, 0), (7, 12), (17, 12), (17, 0), (24, 0), (24, 30), (17, 23), (17, 19), (0, 19)], []),
"5": ([(0, 0), (24, 0), (19, 7), (7, 7), (7, 11.5), (18, 11.5), (24, 17.5), (24, 23), (17, 30), (0, 30), (5, 23), (15, 23), (17, 21), (17, 20),
       (15, 18.5), (0, 18.5)], []),
"6": ([(7, 0), (22, 0), (17, 7), (9, 7), (7, 9), (7, 11.5), (18, 11.5), (24, 17.5), (24, 23), (17, 30), (7, 30), (0, 23), (0, 7)],
      [[(7, 18.5), (15, 18.5), (17, 20), (17, 21), (15, 23), (9, 23), (7, 21)]]),
"7": ([(0, 0), (24, 0), (24, 8), (12, 30), (4, 30), (16, 7), (5, 7)], []),
"8": ([(7, 0), (17, 0), (24, 7), (24, 11), (20.5, 15), (24, 19), (24, 23), (17, 30), (7, 30), (0, 23), (0, 19), (3.5, 15), (0, 11), (0, 7)],
      [[(9, 7), (15, 7), (17, 9), (17, 10), (15, 11.5), (9, 11.5), (7, 10), (7, 9)], [(9, 18.5), (15, 18.5), (17, 20), (17, 21), (15, 23), (9, 23), (7, 21), (7, 20)]]),
}
B_["9"] = (f180(B_["6"][0]), [f180(h) for h in B_["6"][1]])


def blade_mask(ch, w, h, S=4):
    """a blade letter's cover at w x h pixels (supersampled S, more than half a pixel inked)"""
    im = Image.new("L", (w * S, h * S), 0); dr = ImageDraw.Draw(im)
    out_, holes = B_[ch]
    sx, sy = w * S / 24.0, h * S / 30.0
    dr.polygon([(x * sx, y * sy) for x, y in out_], fill=255)
    for hole in holes:
        dr.polygon([(x * sx, y * sy) for x, y in hole], fill=0)
    a = np.asarray(im, float).reshape(h, S, w, S).mean((1, 3)) / 255.0
    return a > 0.5


def blade(out, x, y, s, col, w, h, gap=2, col_fn=None):
    """blade letters into an RGBA array; col_fn(row) -> colour, if the ink changes down the letter"""
    H, W = out.shape[:2]
    for ch in s:
        m = blade_mask(ch, w, h)
        for j, i in zip(*np.nonzero(m)):
            if 0 <= y + j < H and 0 <= x + i < W:
                out[y + j, x + i] = tuple(col_fn(y + j) if col_fn else col) + (255,)
        x += w + gap
    return x


def blade_w(s, w, gap=2):
    return len(s) * (w + gap) - gap


def rule(out, x0, x1, y, col, left_break=True):
    """the broken rule: a dot, a gap, a dash, a gap, the line"""
    c = tuple(col) + (255,)
    if left_break:
        out[y, x0] = c; out[y, x0 + 4:x0 + 9] = c; out[y, x0 + 12:x1 + 1] = c
    else:
        out[y, x0:x1 - 11] = c; out[y, x1 - 8:x1 - 3] = c; out[y, x1] = c
