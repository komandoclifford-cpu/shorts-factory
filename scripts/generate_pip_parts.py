#!/usr/bin/env python3
"""Generate crisp transparent PNG puppet parts for Pip (2x-supersampled, LANCZOS downsample).

Output: assets_cache/pip_parts/*.png
  torso_hoodie, head_{neutral,shocked,smug,panicked,laughing,deadpan} (NO mouth),
  mouth_{A..H,X} (Rhubarb shapes), arm_left, arm_right, legs.
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets_cache" / "pip_parts"
INK = (11, 10, 12, 255)
MUSTARD = (245, 184, 46, 255)
MUSTARD_SHADE = (214, 150, 28, 255)
SKIN = (255, 224, 196, 255)
HAIR = (42, 38, 48, 255)
PANTS = (38, 52, 96, 255)
SHOE = (30, 28, 34, 255)
WHITE = (255, 255, 255, 255)
SS = 2  # supersample


def canvas(w, h):
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def finish(img, name):
    w, h = img.size[0] // SS, img.size[1] // SS
    img.resize((w, h), Image.LANCZOS).save(OUT / name)


def s(v):
    return int(v * SS)


def ell(d, box, fill=None, outline=INK, width=6):
    d.ellipse([s(c) for c in box], fill=fill, outline=outline, width=s(width))


def line(d, pts, width=6, fill=INK):
    d.line([(s(x), s(y)) for x, y in pts], fill=fill, width=s(width), joint="curve")
    r = s(width) // 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([s(x) - r, s(y) - r, s(x) + r, s(y) + r], fill=fill)


# ---------------- torso ----------------
def torso():
    img, d = canvas(360, 400)
    # hoodie body (rounded capsule)
    d.rounded_rectangle([s(40), s(60), s(320), s(380)], radius=s(110), fill=MUSTARD, outline=INK, width=s(9))
    # shade strip (cool-ish shadow side)
    d.rounded_rectangle([s(230), s(80), s(312), s(370)], radius=s(70), fill=MUSTARD_SHADE)
    d.rounded_rectangle([s(40), s(60), s(320), s(380)], radius=s(110), outline=INK, width=s(9))
    # hood collar
    d.ellipse([s(80), s(28), s(280), s(130)], fill=MUSTARD_SHADE, outline=INK, width=s(8))
    d.ellipse([s(112), s(48), s(248), s(112)], fill=(150, 100, 20, 255), outline=INK, width=s(6))
    # kangaroo pocket
    d.rounded_rectangle([s(95), s(255), s(265), s(335)], radius=s(30), outline=INK, width=s(6))
    line(d, [(130, 255), (110, 300)], 5)
    line(d, [(230, 255), (250, 300)], 5)
    # drawstrings
    line(d, [(150, 112), (146, 175), (152, 205)], 5, WHITE)
    line(d, [(210, 112), (214, 175), (208, 205)], 5, WHITE)
    for x, y in ((152, 208), (208, 208)):
        ell(d, (x - 7, y - 3, x + 7, y + 17), fill=INK, outline=INK, width=2)
    # fold lines
    line(d, [(70, 240), (92, 262)], 4)
    line(d, [(290, 240), (270, 262)], 4)
    finish(img, "torso_hoodie.png")


# ---------------- heads (no mouth) ----------------
def head_base(d):
    ell(d, (30, 40, 330, 330), fill=SKIN, width=9)            # face
    # ears
    ell(d, (14, 170, 52, 240), fill=SKIN, width=7)
    ell(d, (308, 170, 346, 240), fill=SKIN, width=7)
    # dark side-part hair
    d.pieslice([s(24), s(20), s(336), s(300)], 180, 360, fill=HAIR, outline=INK, width=s(9))
    d.polygon([(s(60), s(150)), (s(130), s(70)), (s(250), s(60)), (s(330), s(150)),
               (s(300), s(150)), (s(200), s(118)), (s(110), s(150))], fill=HAIR)
    line(d, [(122, 62), (150, 128)], 5, (90, 84, 104, 255))   # part line
    # tuft
    d.polygon([(s(165), s(32)), (s(185), s(0)), (s(205), s(34))], fill=HAIR, outline=INK)


def glasses(d, pupil=(0, 0), size=1.0, lid=0.0, tilt=0.0):
    """Big round glasses. pupil offset, pupil size, lid=0..1 closes top, tilt brows."""
    for cx in (110, 250):
        r = 62
        ell(d, (cx - r, 170 - r, cx + r, 170 + r), fill=WHITE, width=9)
        pr = 15 * size
        px, py = cx + pupil[0], 170 + pupil[1]
        ell(d, (px - pr, py - pr, px + pr, py + pr), fill=INK, outline=INK, width=2)
        d.ellipse([s(px - pr * .35), s(py - pr * .7), s(px + pr * .1), s(py - pr * .2)], fill=WHITE)
        if lid > 0:
            d.pieslice([s(cx - r + 4), s(170 - r + 4), s(cx + r - 4), s(170 + r - 4)], 180, 360,
                       fill=SKIN) if False else None
            d.rectangle([s(cx - r + 6), s(170 - r + 6), s(cx + r - 6), s(170 - r + 6 + 2 * r * lid)], fill=SKIN)
            line(d, [(cx - r + 6, 170 - r + 6 + 2 * r * lid), (cx + r - 6, 170 - r + 6 + 2 * r * lid)], 6)
            ell(d, (cx - r, 170 - r, cx + r, 170 + r), fill=None, width=9)
    line(d, [(172, 168), (188, 168)], 8)  # bridge


def brows(d, l, r, w=8):
    line(d, l, w)
    line(d, r, w)


def head(name, pupil=(0, 0), size=1.0, lid=0.0, lb=((60, 92), (150, 84)), rb=((210, 84), (300, 92)),
         blush=False, tears=False, sweat=False):
    img, d = canvas(360, 340)
    head_base(d)
    glasses(d, pupil, size, lid)
    brows(d, lb, rb)
    if blush:
        for cx in (80, 280):
            d.ellipse([s(cx - 22), s(250), s(cx + 22), s(272)], fill=(255, 150, 140, 150))
    if sweat:
        for x, y in ((330, 120), (22, 110)):
            d.polygon([(s(x), s(y - 22)), (s(x - 12), s(y + 6)), (s(x + 12), s(y + 6))], fill=(120, 200, 255, 255), outline=INK)
            ell(d, (x - 12, y - 4, x + 12, y + 20), fill=(120, 200, 255, 255), width=3)
    if tears:
        for cx in (100, 260):
            ell(d, (cx - 8, 238, cx + 8, 268), fill=(120, 200, 255, 255), width=3)
    finish(img, name)


def heads():
    head("head_neutral.png")
    head("head_shocked.png", size=0.45, lb=((60, 66), (150, 58)), rb=((210, 58), (300, 66)))
    head("head_smug.png", pupil=(14, 6), lid=0.38, lb=((60, 100), (150, 92)), rb=((210, 78), (300, 70)), blush=False)
    head("head_panicked.png", size=0.6, lb=((60, 100), (150, 66)), rb=((210, 66), (300, 100)), sweat=True)
    head("head_laughing.png", lid=0.55, lb=((60, 84), (150, 74)), rb=((210, 74), (300, 84)), blush=True, tears=True)
    head("head_deadpan.png", pupil=(0, 4), size=0.8, lid=0.45, lb=((60, 90), (150, 90)), rb=((210, 90), (300, 90)))


# ---------------- mouths (Rhubarb A-H, X) ----------------
def mouth(name, shape):
    img, d = canvas(120, 90)
    cx, cy = 60, 45
    if shape == "X":      # idle closed, slight smile
        line(d, [(26, 46), (60, 54), (94, 46)], 7)
    elif shape == "A":    # closed M/B/P
        line(d, [(24, 48), (96, 48)], 8)
    elif shape == "B":    # slightly open, teeth (K/S/T)
        d.rounded_rectangle([s(22), s(32), s(98), s(60)], radius=s(12), fill=(90, 28, 40, 255), outline=INK, width=s(7))
        d.rectangle([s(30), s(34), s(90), s(42)], fill=WHITE)
    elif shape == "C":    # open (EH)
        ell(d, (24, 20, 96, 72), fill=(90, 28, 40, 255), width=7)
        d.ellipse([s(40), s(50), s(80), s(68)], fill=(214, 90, 100, 255))
    elif shape == "D":    # wide open (AA)
        ell(d, (18, 8, 102, 82), fill=(90, 28, 40, 255), width=7)
        d.ellipse([s(36), s(54), s(84), s(78)], fill=(214, 90, 100, 255))
        d.rectangle([s(34), s(14), s(86), s(24)], fill=WHITE)
    elif shape == "E":    # rounded (AO/ER)
        ell(d, (36, 16, 84, 74), fill=(90, 28, 40, 255), width=7)
        d.ellipse([s(46), s(48), s(74), s(68)], fill=(214, 90, 100, 255))
    elif shape == "F":    # pucker (UW/OW/W)
        ell(d, (44, 26, 76, 64), fill=(90, 28, 40, 255), width=8)
    elif shape == "G":    # F/V teeth on lip
        d.rounded_rectangle([s(22), s(30), s(98), s(54)], radius=s(10), fill=(90, 28, 40, 255), outline=INK, width=s(7))
        d.rectangle([s(30), s(32), s(90), s(44)], fill=WHITE)
        d.rounded_rectangle([s(30), s(46), s(90), s(60)], radius=s(7), fill=(230, 120, 120, 255), outline=INK, width=s(5))
    elif shape == "H":    # L, tongue up
        ell(d, (26, 20, 94, 70), fill=(90, 28, 40, 255), width=7)
        d.ellipse([s(44), s(28), s(76), s(52)], fill=(214, 90, 100, 255))
        d.rectangle([s(36), s(22), s(84), s(30)], fill=WHITE)
    finish(img, name)


# ---------------- limbs ----------------
def arm(name, mirror=False):
    img, d = canvas(120, 300)
    line(d, [(60, 20), (58, 140), (66, 232)], 20, INK)               # ink outline
    line(d, [(60, 20), (58, 140), (66, 232)], 9, MUSTARD)           # sleeve
    d.line([(s(60), s(150)), (s(66), s(232))], fill=SKIN, width=s(9))
    ell(d, (42, 226, 92, 276), fill=SKIN, width=7)                  # hand
    line(d, [(54, 150), (66, 152)], 5)                              # cuff
    if mirror:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    finish(img, name)


def legs():
    img, d = canvas(240, 300)
    for x0, x1 in ((70, 40), (170, 200)):
        line(d, [(x0, 10), (x0 - (x0 - x1) * 0.3, 200)], 24, INK)
        line(d, [(x0, 10), (x0 - (x0 - x1) * 0.3, 200)], 12, PANTS)
        fx = x0 - (x0 - x1) * 0.3
        d.rounded_rectangle([s(fx - 38 if x0 < 120 else fx - 22), s(200), s(fx + 22 if x0 < 120 else fx + 38), s(250)],
                            radius=s(22), fill=SHOE, outline=INK, width=s(7))
    finish(img, "legs.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    torso()
    heads()
    for k in "ABCDEFGHX":
        mouth(f"mouth_{k}.png", k)
    arm("arm_left.png")
    arm("arm_right.png", mirror=True)
    legs()
    print(f"Wrote {len(list(OUT.glob('*.png')))} parts -> {OUT}")


if __name__ == "__main__":
    main()
