"""the rank letters and block digits in the LOGO'S OWN GRAMMAR (his words, 2026-12-10: "a bit more angular try to match
the style of the logo as close as you can"). Read off his T, N, D: strokes a third of the width; stems cut to a blade's
point; bars' ends slanted; a bar overhanging its stem as a wedge; one long diagonal on the D; triangular counters.
A 24 x 30 box, stroke 7: (outer polygon, holes)."""
import numpy as np
from PIL import Image, ImageDraw
exec(open("sheet.py").read().split("# ---- sheet 1")[0])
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
def bmask(ch, u=1.0):
    im = Image.new("1", (int(round(24 * u)) + 1, int(round(30 * u)) + 1), 0); dr = ImageDraw.Draw(im)
    out, holes = B_[ch]
    dr.polygon([(x * u, y * u) for x, y in out], fill=1)
    for h in holes: dr.polygon([(x * u, y * u) for x, y in h], fill=0)
    return np.array(im, bool)
def blade(img, x, y, s, col, u=1.0, gap=3):
    px = img.load()
    for ch in s:
        m = bmask(ch, u)
        for j, i in zip(*np.nonzero(m)):
            if 0 <= x + i < img.width and 0 <= y + j < img.height: px[x + i, y + j] = col + (255,)
        x += int(round(24 * u)) + gap
    return x
def blade_w(s, u=1.0, gap=3): return len(s) * (int(round(24 * u)) + gap) - gap
if __name__ == "__main__":
    # 1: against the logo
    im = canvas(); lay, d = over(im)
    thin(d, 8, 6, "RANK LETTERS  THE LOGO'S GRAMMAR".replace("'", " "), BONE); rule(d, 8, 312, 16, RED)
    crop = LOGO.crop((50, 40, 270, 135)); lay.alpha_composite(crop, (50, 22))
    x = 8
    for ch in "DCBA": x = blade(lay, x, 124, ch, BONE, 2.0, gap=8)
    blade(lay, x, 124, "S", RED, 2.0)
    x = 8
    for ch in "DCBA": x = blade(lay, x, 196, ch, BONE, 0.9)
    blade(lay, x + 6, 196, "SSS", RED, 0.9)
    blade(lay, 8, 232, "0123456789", BONE, 0.7, gap=3)
    thin(d, 8, 262, "X2   HUD SIZE   DIGITS", DIM); thin(d, 8, 274, "BLADE ENDS  SLANT BARS  WEDGE", DIM)
    p1 = done(im, lay)
    def hud(bg, rk, name, combo, floor, feed, hp, st):
        im = canvas(bg); lay, d = over(im); px = im.load()
        for yy in range(66, 78):
            for xx in range(270, 320): px[xx, yy] = px[xx, 82]
        blade(lay, 312 - blade_w(rk, 0.9), 6, rk, RED if "S" in rk else BONE, 0.9)
        rule(d, 312 - max(60, blade_w(rk, 0.9) + 40), 312, 38, RED, right=False)
        thin(d, 312 - thin_w(name, 2), 43, name, BONE, track=2)
        for n in range(3):
            d.rectangle((276 + n * 13, 56, 276 + n * 13 + 9, 57), ((RED if n == st else BONE) + (255,)))
        if combo:
            wc = blade_w(combo, 0.7); blade(lay, 312 - wc, 64, combo, BONE, 0.7); thin(d, 312 - wc - 10, 78, "X", RED)
        for n, mv in enumerate(feed):
            y = 92 + n * 10; a = 255 if n >= len(feed) - 2 else 150
            thin(d, 304 - thin_w(mv, 2), y, mv, BONE, track=2, a=a); d.point((309, y + 3), RED + (a,)); d.point((310, y + 3), RED + (a,))
        rule(d, 8, 120, 12, BONE); d.line((8, 12, 8 + int(98 * hp), 12), RED + (255,)); thin(d, 8, 17, "FLOOR " + floor, BONE, track=2)
        return done(im, lay)
    p2 = hud("bare6660", "SSS", "SAINTS SHALL SCREAM", "18", "41", ("SLAM", "CRASH", "DIVE", "SLAM", "CRASH", "ROUND"), 0.8, 1)
    p3 = hud("bare240", "D", "DUST", "", "1", (), 1.0, 0)
    OPTS = ["THE PALACE", "THE CRUCIBLE", "RECORDS", "THE DESCENT"]
    im = canvas("bare5200", 0.45); lay, d = over(im)
    lay.alpha_composite(LOGO.resize((208, 130), Image.LANCZOS), (-6, 30)); d.line((214, 20, 214, 268), BONE + (70,))
    for n, o in enumerate(OPTS):
        h = 15; y = 66 + n * 29; w = thin_w(o, 2) + 22; sel = n == 0; x0 = 320 - w - (12 if sel else 0)
        if sel:
            d.polygon([(x0 + 5, y), (320, y), (320, y + h - 1), (x0, y + h - 1)], RED + (255,)); thin(d, x0 + 10, y + 4, o, INK, track=2); star(d, x0 - 12, y + 4, BONE)
        else:
            c = (DIM + (110,)) if n == 3 else (BONE + (170,))
            d.polygon([(x0 + 5, y), (320, y), (320, y + h - 1), (x0, y + h - 1)], (0, 0, 0, 130), outline=c)
            thin(d, x0 + 10, y + 4, o, DIM if n == 3 else BONE, track=2, a=150 if n == 3 else 255)
        d.line((x0 - (30 if sel else 16), y + h // 2, x0 - (16 if sel else 4), y + h // 2), (RED if sel else BONE) + (140,))
    thin(d, 8, 244, "BEST", DIM, track=2); thin(d, 8, 256, "FLOOR 100", BONE, track=2); blade(lay, 8, 268, "SSS", RED, 0.55, gap=2)
    p4 = done(im, lay)
    show([p1, p2, p3, p4], "sheet4_blade.png", labels=["RANK LETTERS AND DIGITS in the logo's grammar (logo above them)", "HUD A, SSS", "HUD A, D", "START MENU B (blocks with a slanted leading edge)"])
