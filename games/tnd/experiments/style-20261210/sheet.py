"""TND style sheets from his logo (2026-12-10). Everything drawn at the Pocket's 320 x 288, shown x3."""
import numpy as np
from PIL import Image, ImageDraw
OUT = "/home/dingosquid42/Workspace/limit/swarm/style/"
LOGO = Image.open("/home/dingosquid42/.claude/uploads/b7c6274f-cd05-4052-8dbb-7d3f7dc49192/b0847829-image.png").convert("RGBA")
Z = np.load(OUT + "frames.npz")
BONE, RED, INK, DIM = (255, 245, 238), (255, 53, 45), (10, 8, 10), (150, 138, 134)
W, H = 320, 288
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
"X2": "", ">": "#....|.#...|..#..|...#.|..#..|.#...|#....",
}
def bits(ch):
    return np.array([[c == "#" for c in r] for r in G[ch].split("|")], bool)
def thin(d, x, y, s, col, track=3, a=255):
    for ch in s:
        b = bits(ch) if ch in G and G[ch] else bits(" ")
        for j, i in zip(*np.nonzero(b)):
            d.point((x + i, y + j), col + (a,))
        x += 5 + track
    return x
def thin_w(s, track=3): return len(s) * (5 + track) - track
def heavy_mask(ch, k):
    """the block letter: the same skeleton, k pixels a cell; diagonal neighbours joined into one slanted stroke; a true
    outer corner cut at 45 degrees by half a cell (the logo's chamfer)"""
    b = bits(ch); hh, ww = b.shape; c = max(1, k // 2)
    im = Image.new("1", (ww * k, hh * k), 0); dr = ImageDraw.Draw(im)
    f = lambda j, i: 0 <= j < hh and 0 <= i < ww and b[j, i]
    for j, i in zip(*np.nonzero(b)):
        x0, y0, x1, y1 = i * k, j * k, i * k + k - 1, j * k + k - 1
        pts = []
        for (dj, di), (px_, py_), (ax, ay), (bx, by) in (((-1, -1), (x0, y0), (0, c), (c, 0)), ((-1, 1), (x1, y0), (-c, 0), (0, c)),
                                                        ((1, 1), (x1, y1), (0, -c), (-c, 0)), ((1, -1), (x0, y1), (c, 0), (0, -c))):
            if not f(j + dj, i) and not f(j, i + di) and not f(j + dj, i + di):
                pts += [(px_ + ax, py_ + ay), (px_ + bx, py_ + by)]
            else:
                pts += [(px_, py_)]
        dr.polygon(pts, fill=1)
        for di in (-1, 1):                                   # (a diagonal neighbour below: one slanted stroke)
            if f(j + 1, i + di) and not f(j + 1, i) and not f(j, i + di):
                X0, Y0 = (i + di) * k, (j + 1) * k
                if di > 0: dr.polygon([(x1, y0), (X0 + k - 1, Y0), (X0 + k - 1, Y0 + k - 1), (X0, Y0 + k - 1), (x0, y1), (x0, y0)], fill=1)
                else: dr.polygon([(x0, y0), (x1, y0), (x1, y1), (X0 + k - 1, Y0 + k - 1), (X0, Y0 + k - 1), (X0, Y0)], fill=1)
    return np.array(im, bool)
def heavy(img, x, y, s, col, k=3, gap=None, a=255):
    gap = k if gap is None else gap
    px = img.load()
    for ch in s:
        m = heavy_mask(ch, k)
        for j, i in zip(*np.nonzero(m)):
            if 0 <= x + i < img.width and 0 <= y + j < img.height:
                px[x + i, y + j] = col + (a,)
        x += 5 * k + gap
    return x
def heavy_w(s, k=3, gap=None): gap = k if gap is None else gap; return len(s) * (5 * k + gap) - gap
def rule(d, x0, x1, y, col, right=True, a=255):
    """the broken rule: a line, a gap, a dash, a gap, a dot -- the breaks at the end named"""
    c = col + (a,)
    if right:
        d.line((x0, y, x1 - 14, y), c); d.line((x1 - 10, y, x1 - 5, y), c); d.point((x1 - 1, y), c)
    else:
        d.line((x0 + 14, y, x1, y), c); d.line((x0 + 5, y, x0 + 10, y), c); d.point((x0, y), c)
STAR = ["...#...", "...#...", "..###..", "#######", "..###..", "...#...", "...#..."]
def star(d, x, y, col):
    for j, r in enumerate(STAR):
        for i, ch in enumerate(r):
            if ch == "#": d.point((x + i, y + j), col + (255,))
def arc_gauge(d, cx, cy, r, frac, col, back):
    """a reticle's arc as a gauge: 270 degrees, gaps at the quarters, ticks outside"""
    for k in range(27):
        a0 = 135 + k * 10 + 1; a1 = a0 + 8
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a1, (col if k < round(27 * frac) else back) + (255,))
    for a in (135, 225, 315, 45):
        x, y = np.cos(np.deg2rad(a)), np.sin(np.deg2rad(a))
        d.line((cx + x * (r + 2), cy + y * (r + 2), cx + x * (r + 4), cy + y * (r + 4)), BONE + (255,))
def canvas(bg=None, dim=1.0):
    if bg is None: return Image.new("RGBA", (W, H), INK + (255,))
    a = (Z[bg].astype(float) * dim).astype(np.uint8)
    return Image.fromarray(a).convert("RGBA")
def over(img):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); return lay, ImageDraw.Draw(lay)
def done(img, lay): return Image.alpha_composite(img, lay)
def show(imgs, name, cols=2, labels=None):
    k = 3; pad = 8; rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (W * k + pad) + pad, rows * (H * k + pad + 14) + pad), (34, 30, 34))
    d = ImageDraw.Draw(sheet)
    for n, im in enumerate(imgs):
        x, y = pad + (n % cols) * (W * k + pad), pad + (n // cols) * (H * k + pad + 14)
        sheet.paste(im.convert("RGB").resize((W * k, H * k), Image.NEAREST), (x, y + 14))
        if labels: d.text((x, y), labels[n], fill=(200, 200, 200))
    sheet.save(OUT + name); print(name, sheet.size)

# ---- sheet 1: the language --------------------------------------------------------------------------------------
im = canvas(); lay, d = over(im)
thin(d, 8, 6, "TND STYLE SHEET", BONE); rule(d, 8, 312, 16, RED)
thin(d, 8, 24, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:13], BONE); thin(d, 8, 35, "NOPQRSTUVWXYZ", BONE)
thin(d, 8, 46, "0123456789 . : - / %", BONE)
thin(d, 8, 60, "THIN CAPITALS 5 X 7 TRACK 3", DIM)
rule(d, 8, 312, 72, BONE, a=120)
x = heavy(lay, 8, 80, "DCBAS", BONE, k=4); heavy(lay, x + 6, 80, "SSS", RED, k=4)
heavy(lay, 8, 114, "0123456789", BONE, k=3)
thin(d, 8, 140, "BLOCK LETTERS  RANK  FLOOR  COMBO", DIM)
rule(d, 8, 312, 152, BONE, a=120)
for n, (c, nm) in enumerate(((BONE, "BONE"), (RED, "RED"), (DIM, "ASH"), (INK, "INK"))):
    d.rectangle((8 + n * 76, 160, 8 + n * 76 + 20, 172), c + (255,), outline=BONE + (255,)); thin(d, 34 + n * 76, 163, nm, BONE, track=2)
rule(d, 8, 150, 186, RED); rule(d, 170, 312, 186, RED, right=False); thin(d, 8, 192, "BROKEN RULE", DIM)
arc_gauge(d, 40, 236, 22, 0.70, RED, (70, 40, 40)); heavy(lay, 31, 227, "7", BONE, k=3); thin(d, 8, 266, "ARC GAUGE", DIM)
star(d, 110, 216, BONE); thin(d, 122, 216, "CURSOR", BONE); star(d, 110, 232, RED); thin(d, 122, 232, "NEW BEST", RED)
for n in range(3):
    d.rectangle((110 + n * 14, 250, 110 + n * 14 + 9, 252), ((RED if n == 1 else BONE) + (255,)))
thin(d, 156, 248, "STANCE", DIM)
d.rectangle((216, 214, 312, 226), RED + (255,)); thin(d, 222, 217, "SELECTED", INK, track=2)
d.rectangle((228, 232, 312, 244), None, outline=BONE + (160,)); thin(d, 234, 235, "OPTION", BONE, track=2)
d.rectangle((240, 250, 312, 262), None, outline=DIM + (110,)); thin(d, 246, 253, "LOCKED", DIM, track=2)
thin(d, 216, 268, "SLIM BLOCKS", DIM)
s1 = done(im, lay)

# ---- sheet 2: the HUD, now and proposed -------------------------------------------------------------------------
now = canvas("hud6660")
im = canvas("bare6660"); lay, d = over(im)
d.rectangle((270, 30, 319, 45), (0, 0, 0, 0))
px = im.load()
for yy in range(66, 78):
    for xx in range(270, 320): px[xx, yy] = px[xx, 82]                         # (the old pips painted out)
wr = heavy_w("SSS", 4, 3); heavy(lay, 312 - wr, 6, "SSS", RED, k=4, gap=3)
rule(d, 190, 312, 38, RED, right=False)
t = "SAINTS SHALL SCREAM"; thin(d, 312 - thin_w(t, 2), 43, t, BONE, track=2)
for n in range(3):
    d.rectangle((276 + n * 13, 56, 276 + n * 13 + 9, 57), ((RED if n == 1 else BONE) + (255,)))
wc = heavy_w("18", 3); heavy(lay, 312 - wc, 64, "18", BONE, k=3); thin(d, 312 - wc - 10, 78, "X", RED)
for n, mv in enumerate(("SLAM", "CRASH", "DIVE", "SLAM", "CRASH", "ROUND")):
    y = 92 + n * 10; a = 255 if n >= 4 else 150
    thin(d, 304 - thin_w(mv, 2), y, mv, BONE, track=2, a=a); d.point((309, y + 3), RED + (a,)); d.point((310, y + 3), RED + (a,))
rule(d, 8, 120, 12, BONE); d.line((8, 12, 86, 12), RED + (255,)); thin(d, 8, 17, "FLOOR 41", BONE, track=2)
hud = done(im, lay)
# variant: health as the arc
im = canvas("bare6660"); lay, d = over(im); px = im.load()
for yy in range(66, 78):
    for xx in range(270, 320): px[xx, yy] = px[xx, 82]
arc_gauge(d, 292, 30, 22, 0.75, RED, (70, 30, 30))
heavy(lay, 292 - heavy_w("S", 4) // 2, 16, "S", RED, k=4)
t = "SSS"; thin(d, 292 - thin_w(t, 2) // 2, 56, t, BONE, track=2)
wc = heavy_w("18", 3); heavy(lay, 312 - wc, 70, "18", BONE, k=3); thin(d, 312 - wc - 10, 84, "X", RED)
for n, mv in enumerate(("SLAM", "CRASH", "ROUND")):
    y = 98 + n * 10; thin(d, 304 - thin_w(mv, 2), y, mv, BONE, track=2, a=150 + 50 * n); d.point((309, y + 3), RED + (255,))
rule(d, 8, 110, 12, BONE); thin(d, 8, 17, "FLOOR 41", BONE, track=2)
hud2 = done(im, lay)

# ---- sheet 3: the start menu -------------------------------------------------------------------------------------
def blocks(d, opts, sel, y0, x_right=320, h=13, gap=5, step=12, locked=()):
    """slim blocks toward the right, one an option: the chosen one red and longest, a star before it"""
    for n, o in enumerate(opts):
        y = y0 + n * (h + gap); w = thin_w(o, 2) + 22
        x0 = x_right - w - (step if n == sel else 0)
        if n == sel:
            d.rectangle((x0, y, x_right, y + h - 1), RED + (255,)); thin(d, x0 + 8, y + 3, o, INK, track=2); star(d, x0 - 12, y + 3, BONE)
        elif n in locked:
            d.rectangle((x0, y, x_right, y + h - 1), (0, 0, 0, 120), outline=DIM + (110,)); thin(d, x0 + 8, y + 3, o, DIM, track=2, a=150)
        else:
            d.rectangle((x0, y, x_right, y + h - 1), (0, 0, 0, 140), outline=BONE + (170,)); thin(d, x0 + 8, y + 3, o, BONE, track=2)
        d.line((x0 - (30 if n == sel else 16), y + h // 2, x0 - (16 if n == sel else 4), y + h // 2), (RED if n == sel else BONE) + (140,))
OPTS = ["THE PALACE", "THE CRUCIBLE", "RECORDS", "THE DESCENT"]
# A: his logo whole, high; the blocks low on the right
im = canvas("bare5200", 0.45); lay, d = over(im)
lay.alpha_composite(LOGO, (0, -8))
blocks(d, OPTS, 0, 196, locked=(3,))
thin(d, 8, 262, "BEST", DIM, track=2); thin(d, 8, 273, "FLOOR 100  SSS", BONE, track=2)
mA = done(im, lay)
# B: the logo smaller, left; the blocks down the right side
im = canvas("bare5200", 0.45); lay, d = over(im)
small = LOGO.resize((208, 130), Image.LANCZOS); lay.alpha_composite(small, (-6, 30))
d.line((214, 20, 214, 268), BONE + (70,))
blocks(d, OPTS, 1, 66, h=15, gap=14, locked=(3,))
thin(d, 8, 262, "BEST", DIM, track=2); thin(d, 8, 273, "FLOOR 100  SSS", BONE, track=2)
mB = done(im, lay)
# C: the pause, in the dark (his rule: menus live in black)
im = canvas(); lay, d = over(im)
small = LOGO.resize((128, 80), Image.LANCZOS); lay.alpha_composite(small, (8, 8))
thin(d, 12, 104, "PAUSED", BONE); rule(d, 12, 150, 116, RED)
thin(d, 12, 126, "FLOOR 41", BONE, track=2); thin(d, 12, 138, "COMBO 18", BONE, track=2); thin(d, 12, 150, "RANK", BONE, track=2); heavy(lay, 60, 147, "SSS", RED, k=2, gap=2)
blocks(d, ["RESUME", "RETRY", "LEAVE"], 0, 120, h=15, gap=12)
mC = done(im, lay)
# D: the records / judgment
im = canvas(); lay, d = over(im)
thin(d, 12, 12, "THE PALACE / JUDGMENT", BONE); rule(d, 12, 308, 24, RED)
heavy(lay, 12, 36, "SSS", RED, k=5, gap=4); thin(d, 104, 40, "SAINTS SHALL SCREAM", BONE, track=2); star(d, 104, 56, RED); thin(d, 116, 56, "NEW BEST", RED, track=2)
for n, (a_, b_) in enumerate((("FLOOR", "100"), ("COMBO", "86"), ("TIME", "57:02"), ("EXECUTIONS", "61"))):
    y = 92 + n * 16; thin(d, 12, y, a_, DIM, track=2); thin(d, 200 - thin_w(b_, 2), y, b_, BONE, track=2); d.line((12, y + 10, 200, y + 10), BONE + (40,))
thin(d, 12, 166, "STANCE", DIM, track=2)
x = 12
for nm, fr, c in (("BOXER", 0.40, RED), ("RUN", 0.34, BONE), ("TANK", 0.25, DIM)):
    w = int(280 * fr); d.rectangle((x, 180, x + w - 3, 184), c + (255,)); thin(d, x, 190, nm, c, track=2); x += w
blocks(d, ["AGAIN", "RETURN"], 0, 230, h=15, gap=10)
mD = done(im, lay)

show([s1, now, hud, hud2], "sheet1_language_hud.png", labels=["1. THE LANGUAGE", "2. THE HUD NOW (your last session)", "3. HUD, PROPOSED A", "4. HUD, PROPOSED B (rank inside an arc gauge)"])
show([mA, mB, mC, mD], "sheet2_menus.png", labels=["5. START MENU A: logo whole, blocks low right", "6. START MENU B: logo left, blocks down the right", "7. PAUSE, in the dark", "8. JUDGMENT / RECORDS"])
for nm, im_ in (("menuA", mA), ("menuB", mB), ("hudA", hud)): im_.convert("RGB").save(OUT + nm + "_320x288.png")
