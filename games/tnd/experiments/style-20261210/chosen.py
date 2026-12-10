"""his choices (2026-12-10): HUD A, menu B, rank names thin, the rank letters more angular -- drawn as polygons after
the logo's N and D: straight strokes, 45-degree cuts, a long cut on one corner."""
import numpy as np
from PIL import Image, ImageDraw
exec(open("sheet.py").read().split("# ---- sheet 1")[0])
RANK = {   # a 20 x 28 box, stroke 5; outer polygon, then holes
"D": ([(0, 0), (14, 0), (20, 6), (20, 18), (10, 28), (0, 28)], [[(5, 5), (12, 5), (15, 8), (15, 16), (8, 23), (5, 23)]]),
"C": ([(6, 0), (20, 0), (20, 5), (8, 5), (5, 8), (5, 20), (8, 23), (20, 23), (20, 28), (6, 28), (0, 22), (0, 6)], []),
"B": ([(0, 0), (14, 0), (19, 5), (19, 10), (16, 13.5), (20, 17.5), (20, 23), (15, 28), (0, 28)],
      [[(5, 5), (12, 5), (14, 7), (14, 9), (12, 11), (5, 11)], [(5, 16), (13, 16), (15, 18), (15, 21), (13, 23), (5, 23)]]),
"A": ([(7, 0), (13, 0), (20, 10), (20, 28), (15, 28), (15, 20), (5, 20), (5, 28), (0, 28), (0, 10)],
      [[(9, 5), (11, 5), (15, 11), (15, 15), (5, 15), (5, 11)]]),
"S": ([(6, 0), (20, 0), (20, 5), (8, 5), (5, 8), (5, 9), (8, 11.5), (15, 11.5), (20, 16.5), (20, 22), (14, 28), (0, 28), (0, 23),
       (12, 23), (15, 20), (15, 19), (12, 16.5), (5, 16.5), (0, 11.5), (0, 6)], []),
}
def rank_mask(ch, u=1.0):
    im = Image.new("1", (int(20 * u) + 1, int(28 * u) + 1), 0); dr = ImageDraw.Draw(im)
    out, holes = RANK[ch]
    dr.polygon([(x * u, y * u) for x, y in out], fill=1)
    for h in holes: dr.polygon([(x * u, y * u) for x, y in h], fill=0)
    return np.array(im, bool)
def rank(img, x, y, s, col, u=1.0, gap=3):
    px = img.load()
    for ch in s:
        m = rank_mask(ch, u)
        for j, i in zip(*np.nonzero(m)):
            if 0 <= x + i < img.width and 0 <= y + j < img.height: px[x + i, y + j] = col + (255,)
        x += int(20 * u) + gap
    return x
def rank_w(s, u=1.0, gap=3): return len(s) * (int(20 * u) + gap) - gap

# 1: the rank letters
im = canvas(); lay, d = over(im)
thin(d, 8, 6, "RANK LETTERS  ANGULAR", BONE); rule(d, 8, 312, 16, RED)
x = 8
for ch in "DCBAS": x = rank(lay, x, 26, ch, BONE, 1.0) + 6
rank(lay, 8, 66, "S", RED); rank(lay, 44, 66, "SS", RED); rank(lay, 104, 66, "SSS", RED)
thin(d, 8, 100, "20 X 28  AS ON THE HUD", DIM)
x = 8
for ch in "DCBAS": x = rank(lay, x, 116, ch, BONE, 2.0, gap=6) + 4
rank(lay, 8, 182, "SSS", RED, 2.0, gap=6)
lay.alpha_composite(LOGO.resize((144, 90), Image.LANCZOS), (172, 184))
thin(d, 8, 250, "X 2  JUDGMENT", DIM)
p1 = done(im, lay)
# 2: HUD A with them
im = canvas("bare6660"); lay, d = over(im); px = im.load()
for yy in range(66, 78):
    for xx in range(270, 320): px[xx, yy] = px[xx, 82]
rank(lay, 312 - rank_w("SSS"), 6, "SSS", RED)
rule(d, 190, 312, 38, RED, right=False)
t = "SAINTS SHALL SCREAM"; thin(d, 312 - thin_w(t, 2), 43, t, BONE, track=2)
for n in range(3):
    d.rectangle((276 + n * 13, 56, 276 + n * 13 + 9, 57), ((RED if n == 1 else BONE) + (255,)))
wc = heavy_w("18", 3); heavy(lay, 312 - wc, 64, "18", BONE, k=3); thin(d, 312 - wc - 10, 78, "X", RED)
for n, mv in enumerate(("SLAM", "CRASH", "DIVE", "SLAM", "CRASH", "ROUND")):
    y = 92 + n * 10; a = 255 if n >= 4 else 150
    thin(d, 304 - thin_w(mv, 2), y, mv, BONE, track=2, a=a); d.point((309, y + 3), RED + (a,)); d.point((310, y + 3), RED + (a,))
rule(d, 8, 120, 12, BONE); d.line((8, 12, 86, 12), RED + (255,)); thin(d, 8, 17, "FLOOR 41", BONE, track=2)
p2 = done(im, lay)
# 3: a low rank, for the look of D on glass
im = canvas("bare240"); lay, d = over(im)
rank(lay, 312 - rank_w("D"), 6, "D", BONE)
rule(d, 230, 312, 38, RED, right=False); thin(d, 312 - thin_w("DUST", 2), 43, "DUST", BONE, track=2)
for n in range(3):
    d.rectangle((276 + n * 13, 56, 276 + n * 13 + 9, 57), ((RED if n == 0 else BONE) + (255,)))
rule(d, 8, 120, 12, BONE); d.line((8, 12, 112, 12), RED + (255,)); thin(d, 8, 17, "FLOOR 1", BONE, track=2)
p3 = done(im, lay)
# 4: menu B
OPTS = ["THE PALACE", "THE CRUCIBLE", "RECORDS", "THE DESCENT"]
def blocks(d, opts, sel, y0, x_right=320, h=13, gap=5, step=12, locked=()):
    for n, o in enumerate(opts):
        y = y0 + n * (h + gap); w = thin_w(o, 2) + 22
        x0 = x_right - w - (step if n == sel else 0)
        if n == sel:
            d.rectangle((x0, y, x_right, y + h - 1), RED + (255,)); thin(d, x0 + 8, y + (h - 7) // 2, o, INK, track=2); star(d, x0 - 12, y + (h - 7) // 2, BONE)
        elif n in locked:
            d.rectangle((x0, y, x_right, y + h - 1), (0, 0, 0, 120), outline=DIM + (110,)); thin(d, x0 + 8, y + (h - 7) // 2, o, DIM, track=2, a=150)
        else:
            d.rectangle((x0, y, x_right, y + h - 1), (0, 0, 0, 140), outline=BONE + (170,)); thin(d, x0 + 8, y + (h - 7) // 2, o, BONE, track=2)
        d.line((x0 - (30 if n == sel else 16), y + h // 2, x0 - (16 if n == sel else 4), y + h // 2), (RED if n == sel else BONE) + (140,))
im = canvas("bare5200", 0.45); lay, d = over(im)
lay.alpha_composite(LOGO.resize((208, 130), Image.LANCZOS), (-6, 30))
d.line((214, 20, 214, 268), BONE + (70,))
blocks(d, OPTS, 0, 66, h=15, gap=14, locked=(3,))
thin(d, 8, 250, "BEST", DIM, track=2); thin(d, 8, 262, "FLOOR 100", BONE, track=2); rank(lay, 8, 272, "SSS", RED, 0.5, gap=2)
p4 = done(im, lay)
show([p1, p2, p3, p4], "sheet3_chosen.png", labels=["RANK LETTERS, ANGULAR (hand-drawn polygons)", "HUD A with them, at SSS", "HUD A at D", "START MENU B"])
