"""title.py -- the start menu: Terminal Limit's, made scary.

The player, 2026-12-20: "we need a scary terminal limit start menu"; asked, he chose "A room behind it" (a dim painted
room behind the title, its lamp flickering, a pawn shambling slowly toward the camera), "NEW GAME + CONTINUE"
(CONTINUE greyed until there is a save) and "Title only" ("TERMINAL LIMIT", no subtitle).

Terminal Limit's start menu (terminal-horizon/.archive/temp/game/menus/start_menu/system.py, menus/config.py): the
title in Compacta, TEXT_ACCENT (255, 25, 55), top left, SIZE_MASSIVE; the buttons in a column at y 0.425, width 0.5,
the chosen one filled (80, 80, 120) with a light border, the rest (42, 42, 42); its postfx: PSX colour depth and
dither, CRT scanlines, chromatic aberration, vignette, desaturation, a tint. All of it is BAKED into two pictures
here -- the lamp on and the lamp off -- over the painted room; the cart flickers between them and walks the pawn.

The room, its lamps, the flicker's rhythm and the pawn's walk are MINE, placeholders. The font is Terminal Limit's
(not in this repository: TL_FONT, or terminal-horizon's assets).
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

import paint
import rooms as R

TL_FONT = Path(os.environ.get("TL_FONT", Path.home() / "Workspace/scratch/Z/main/terminal-horizon/assets/fonts"
                                                         "/Compacta Regular.otf"))
ACCENT = (255, 25, 55)
CHOSEN, CHOSEN_EDGE = (80, 80, 120), (180, 180, 200)
DIMBOX, DIMEDGE, DIMTEXT = (30, 28, 34), (70, 68, 76), (95, 92, 100)
TEXT = (235, 235, 235)

# the player, 2026-12-20: "can you stylisze the start menu a bit more"; shown three mockups
# (swarm/horror/title-styles/styles.png) he chose "Worn": a smaller letter-spaced title low on the left, eaten by grime
# and scratches, a red glow behind it; the menu bare text with a red cursor; a heavy vignette and grain.
# TITLE_STYLE=tl brings back the first menu (the big title, TL's boxed buttons). The numbers are MINE.
STYLE = os.environ.get("TITLE_STYLE", "worn")
WORN = dict(size=52, track=4, x=20, y=0.50, glow=5, eat=0.68, menu=20, menu_gap=24, menu_drop=66,
            vign=0.75, grain=0.06, tint=(1.1, 0.88, 0.85))

PAWN_FAR, PAWN_NEAR = 13.2, 2.2          # where the pawn starts, and where the black takes it (z, world units)


def room(lamp=True):
    """a long corridor, the camera low at its near end; a lamp halfway (it flickers); a sick green one at the far end
    he comes out of"""
    r = R.Room("title", -1.8, 0.0, 1.8, 14.0, 3.2, floor="tile", wall="plaster", ambient=(0.02, 0.02, 0.03))
    r.boxes = [R.Box(1.25, 4.2, 1.75, 5.4, 2.0, "metal"),          # a cabinet on the right
               R.Box(-1.75, 7.4, -1.25, 9.2, 2.2, "wood"),         # shelves on the left
               R.Box(0.6, 10.6, 1.4, 11.4, 0.8, "wood")]           # a crate, far
    r.lamps = [R.Lamp(-0.2, 2.9, 12.8, rgb=(0.55, 1.0, 0.6), power=3.0, key=not lamp)]
    if lamp:
        r.lamps.insert(0, R.Lamp(0.0, 2.9, 6.5, rgb=(1.0, 0.85, 0.6), power=7.0, key=True))
    else:
        r.lamps.append(R.Lamp(1.2, 0.6, 1.2, rgb=(1.0, 0.15, 0.1), power=1.2))   # the red of an exit sign, low
    r.cams = [R.Camera(-1.35, 1.0, 0.45, 0, 0, (r.x0, r.z0, r.x1, r.z1))]
    import house
    yaw, pitch = house.aim(-1.35, 1.0, 0.45, 0.35, 0.6, 9.0)
    r.cams[0].yaw, r.cams[0].pitch = yaw, pitch
    return r


def _spaced(d, xy, text, font, fill, track):
    x, y = xy
    for c in text:
        d.text((x, y), c, font=font, fill=fill)
        x += d.textlength(c, font=font) + track


def _overlay_worn():
    """the Worn menu: RGBA at the glass's size -- the title eaten by grime, its glow, the bare menu and its cursor"""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    from zeta import spec
    W, H, k = spec.W, spec.H, WORN
    title, track = "TERMINAL LIMIT", k["track"]
    size = k["size"]
    while True:
        big = ImageFont.truetype(str(TL_FONT), size)
        probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        if sum(probe.textlength(c, font=big) for c in title) + track * (len(title) - 1) <= W - 2 * k["x"]:
            break
        size -= 2
    x, y = k["x"], int(H * k["y"])
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _spaced(ImageDraw.Draw(glow), (x, y), title, big, (200, 0, 30, 170), track)
    glow = glow.filter(ImageFilter.GaussianBlur(k["glow"]))
    t = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _spaced(ImageDraw.Draw(t), (x, y), title, big, ACCENT + (255,), track)
    rnd = np.random.default_rng(7)
    a = np.asarray(t).copy()
    grime = np.asarray(Image.fromarray((rnd.random((H // 3, W // 3)) * 255).astype(np.uint8))
                       .resize((W, H), Image.BILINEAR)) / 255.0
    scratch = np.zeros((H, W), bool)
    for _ in range(40):                                                  # vertical scratches down the print
        sx = rnd.integers(0, W)
        scratch[:, sx:sx + 1] = rnd.random() > 0.5
    eat = (grime > k["eat"]) | (rnd.random((H, W)) > 0.93) | (scratch & (rnd.random((H, W)) > 0.4))
    a[..., 3] = np.where(eat, (a[..., 3] * 0.15).astype(np.uint8), a[..., 3])
    a[..., :3] = (a[..., :3] * (0.75 + 0.25 * grime[..., None])).astype(np.uint8)
    img = Image.alpha_composite(glow, Image.fromarray(a))
    d = ImageDraw.Draw(img)
    small = ImageFont.truetype(str(TL_FONT), k["menu"])
    for i, (label, chosen) in enumerate((("NEW GAME", True), ("CONTINUE", False))):
        yy = y + k["menu_drop"] + i * k["menu_gap"]
        if chosen:                                                       # the cursor
            d.polygon([(x + 2, yy + 5), (x + 2, yy + 17), (x + 10, yy + 11)], fill=ACCENT + (255,))
        _spaced(d, (x + 18, yy), label, small, ((230, 225, 215) if chosen else (85, 80, 85)) + (255,), 2)
    return np.asarray(img).astype(np.float64) / 255.0


def _overlay():
    """the menu: RGBA at the glass's size (spec.W x spec.H) -- the title, its red split (TL's aberration), the buttons"""
    from PIL import Image, ImageDraw, ImageFont
    from zeta import spec
    W, H = spec.W, spec.H
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    big = ImageFont.truetype(str(TL_FONT), 74)
    title = "TERMINAL LIMIT"
    x0, y0, x1, y1 = d.textbbox((0, 0), title, font=big)
    while x1 - x0 > W - 16:
        big = ImageFont.truetype(str(TL_FONT), big.size - 2)
        x0, y0, x1, y1 = d.textbbox((0, 0), title, font=big)
    tx, ty = (W - (x1 - x0)) // 2 - x0, 18 - y0
    d.text((tx - 1, ty), title, font=big, fill=(120, 0, 30, 200))         # the aberration: a darker red, a pixel left
    d.text((tx + 1, ty + 1), title, font=big, fill=(20, 0, 40, 160))      # and a violet one under it
    d.text((tx, ty), title, font=big, fill=ACCENT + (255,))
    small = ImageFont.truetype(str(TL_FONT), 22)
    bw, bh, gap = W // 2, 24, 6
    bx, by = (W - bw) // 2, int(H * 0.56)
    for i, (label, chosen) in enumerate((("NEW GAME", True), ("CONTINUE", False))):
        y = by + i * (bh + gap)
        fill, edge, ink = (CHOSEN, CHOSEN_EDGE, TEXT) if chosen else (DIMBOX, DIMEDGE, DIMTEXT)
        d.rectangle((bx, y, bx + bw - 1, y + bh - 1), fill=fill + (200 if chosen else 170,), outline=edge + (255,))
        lx0, ly0, lx1, ly1 = d.textbbox((0, 0), label, font=small)
        d.text((bx + (bw - (lx1 - lx0)) // 2 - lx0, y + (bh - (ly1 - ly0)) // 2 - ly0), label, font=small,
               fill=ink + (255,))
    return np.asarray(img).astype(np.float64) / 255.0


def pictures():
    """the two backdrops (lamp on, lamp off): (color555, depth, shadow) each, the menu baked over the room -- and the
    camera"""
    from zeta import spec
    worn = STYLE == "worn"
    ov = _overlay_worn() if worn else _overlay()
    a = ov[..., 3:4]
    ys, xs = np.mgrid[0:spec.H, 0:spec.W]
    rr = np.hypot((xs - spec.W / 2) / (spec.W / 2), (ys - spec.H / 2) / (spec.H / 2))
    vign = np.clip(1 - WORN["vign"] * np.clip(rr - 0.45, 0, None) ** 1.4, 0, 1)[..., None]
    out = []
    for lamp in (True, False):
        r = room(lamp)
        col, z, sh = paint.paint(r, r.cams[0])
        rgb = np.stack(((col >> 10) & 31, (col >> 5) & 31, col & 31), -1) / 31.0
        lum = rgb.mean(-1, keepdims=True)
        if worn:                                                           # colder, darker at the edges
            rgb = (rgb * 0.75 + lum * 0.25) * np.array(WORN["tint"]) * vign
        else:
            rgb = rgb * 0.8 + lum * 0.2 * np.array([1.15, 0.85, 0.9])      # TL's desaturation, and a red tint
        rgb = rgb * (1 - a) + ov[..., :3] * a
        if worn:                                                           # grain: a new one each picture, so
            g = np.random.default_rng(1 + lamp).random((spec.H, spec.W, 1))  # the flicker stirs it
            rgb = rgb + (g - 0.5) * WORN["grain"]
        rgb[1::2] *= 0.82                                                  # TL's scanlines
        th = paint.BAYER[ys % 4, xs % 4][..., None]
        c5 = np.clip(np.floor(rgb * 31 + th * 0.999), 0, 31).astype(np.int64)
        col = (c5[..., 0] << 10) | (c5[..., 1] << 5) | c5[..., 2]
        z = np.where(a[..., 0] > 0.5, 1, z)                                # the menu is in front of everything
        sh = np.where(a[..., 0] > 0.5, False, sh)
        out.append((col, z, sh))
    return out, room(True).cams[0]


def pawn_light():
    """the tint a body wears walking down the corridor's middle, a cell of z at a time: (lit, dim) words of 5:5:5"""
    out = []
    for lamp in (True, False):
        r = room(lamp)
        gw, gh, lw = paint.body_light(r)
        cx = int((0.0 - r.x0) / paint.GRID)
        out.append([lw[cz * gw + min(cx, gw - 1)] for cz in range(gh)])
    return out


def flicker(n=256, seed=0x7171):
    """the lamp: on, mostly; a stutter now and then; once in a while dark for a beat (1 on, 0 off), a frame each"""
    import random
    rnd = random.Random(seed)
    f = [1] * n
    i = 30
    while i < n:
        kind = rnd.random()
        if kind < 0.5:                                    # a stutter: off-on-off
            for k, v in enumerate((0, 0, 1, 0, 1, 1, 0)):
                if i + k < n:
                    f[i + k] = v
            i += rnd.randint(25, 60)
        else:                                             # a dark beat
            for k in range(rnd.randint(8, 22)):
                if i + k < n:
                    f[i + k] = 0
            i += rnd.randint(40, 90)
    return f


if __name__ == "__main__":
    pics, cam = pictures()
    for i, (col, z, sh) in enumerate(pics):
        paint.preview(col, paint.OUT / f"title_{'lit' if i == 0 else 'dark'}.png")
    print("previews in", paint.OUT, "| flicker on", sum(flicker()), "of 256 frames")
