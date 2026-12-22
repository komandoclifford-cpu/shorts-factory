"""
Ultra-crisp 2.5D Inked Pip Character Card for Real 3D Blender Cycles Scenes.
Matches src/character/pipCanvas.ts exactly:
- Oversized round glasses (#1C1826), dark side-part hair (#2A2136), bright mustard-yellow hoodie (#F5B82E)
- Thin expressive black limbs (#16121C), navy/slate sneakers (#364060) with cream soles (#F6F3EC)
- 8 expressions: neutral, curious, smug, shocked, panicked, laughing, confused, deadpan
- 4 mouth shapes (closed + 3 speech amplitudes) + blink
- Poses: default, float, excited_watch, hands_on_head, eyebrow_raised, hold_rulers
- Accessories: none, astronaut_helmet, headset
- Blender shader: CLIP alpha > 0.15 -> Mix(TransparentBSDF, PrincipledBSDF roughness=0.90)
  so real 3D lights illuminate Pip AND Pip casts a true soft 3D shadow with ZERO rectangular box!
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw

PIP_W = 680
PIP_H = 1040
SS = 2  # 2x supersampling for razor-sharp ink edges

INK = (22, 18, 28, 255)            # #16121C
SKIN = (255, 227, 200, 255)        # #FFE3C8
SKIN_SHADE = (236, 208, 194, 255)  # #ECD0C2
HAIR = (42, 33, 54, 255)           # #2A2136
HAIR_HI = (70, 57, 89, 255)        # #463959
HOODIE = (245, 184, 46, 255)       # #F5B82E
HOODIE_SHADE = (217, 149, 24, 255) # #D99518
HOODIE_INNER = (194, 125, 20, 255) # #C27D14
GLASSES = (28, 24, 38, 255)        # #1C1826
LENS_FILL = (215, 242, 255, 92)
SNEAKER = (54, 64, 96, 255)        # #364060
SOLE = (246, 243, 236, 255)        # #F6F3EC
WHITE = (255, 255, 255, 255)
MOUTH_DARK = (84, 34, 48, 255)
TONGUE = (232, 122, 136, 255)
SWEAT = (139, 216, 255, 255)


def _s(v: float) -> float:
    return v * SS


def _poly_arc(cx, cy, rx, ry, a0_deg, a1_deg, steps=24):
    pts = []
    for i in range(steps + 1):
        ang = math.radians(a0_deg + (a1_deg - a0_deg) * (i / float(steps)))
        pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
    return pts


def _draw_thick_line(d: ImageDraw.ImageDraw, pts, width: float, fill=INK):
    if len(pts) < 2:
        return
    d.line(pts, fill=fill, width=max(1, int(round(width))), joint="curve")
    r = width * 0.5
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def _qbezier(p0, p1, p2, steps=18):
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def _cbezier(p0, p1, p2, p3, steps=22):
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def _draw_sneaker(d: ImageDraw.ImageDraw, x: float, gy: float, direction: int):
    sw = _s(1)
    def px(dx, dy):
        return (x + direction * dx * sw, gy + dy * sw)

    body = [px(-24, -6), px(-22, -26), px(14, -26), px(34, -20), px(44, -6)]
    d.polygon(body, fill=SNEAKER)
    _draw_thick_line(d, body + [body[0]], _s(9), INK)
    sole = [px(-24, -10), px(44, -10), px(44, 0), px(-24, 0)]
    d.polygon(sole, fill=SOLE)
    _draw_thick_line(d, sole + [sole[0]], _s(7), INK)


def _draw_ruler_inch(d: ImageDraw.ImageDraw, hx: float, hy: float):
    # Classic yellow wooden inch ruler angled gently outward
    w, h = _s(42), _s(190)
    layer = Image.new("RGBA", (int(w + _s(40)), int(h + _s(40))), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x0, y0 = _s(20), _s(20)
    ld.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=int(_s(5)), fill=(242, 198, 65, 255), outline=INK, width=int(_s(7)))
    for i in range(1, 8):
        yy = y0 + i * (h / 8.0)
        ln = w * 0.56 if i % 2 == 0 else w * 0.36
        ld.line([(x0 + _s(3), yy), (x0 + ln, yy)], fill=INK, width=int(_s(4)))
    rot = layer.rotate(18, expand=True, resample=Image.BICUBIC)
    return rot, (int(hx - rot.width * 0.55), int(hy - rot.height * 0.72))


def _draw_ruler_metric(d: ImageDraw.ImageDraw, hx: float, hy: float):
    # Sleek steel-blue metric ruler angled outward
    w, h = _s(42), _s(190)
    layer = Image.new("RGBA", (int(w + _s(40)), int(h + _s(40))), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x0, y0 = _s(20), _s(20)
    ld.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=int(_s(5)), fill=(108, 174, 224, 255), outline=INK, width=int(_s(7)))
    for i in range(1, 14):
        yy = y0 + i * (h / 14.0)
        ln = w * 0.58 if i % 5 == 0 else (w * 0.40 if i % 2 == 0 else w * 0.28)
        ld.line([(x0 + _s(3), yy), (x0 + ln, yy)], fill=(22, 34, 52, 255), width=int(_s(3)))
    rot = layer.rotate(-18, expand=True, resample=Image.BICUBIC)
    return rot, (int(hx - rot.width * 0.45), int(hy - rot.height * 0.72))


def render_pip_png(
    out_path: Path,
    expression: str = "neutral",
    pose: str = "default",
    accessory: str = "none",
    mouth_level: int = 0,
    blink: bool = False,
) -> Path:
    """Render an ultra-crisp 680x1040 RGBA PNG of Pip via 2x supersampling."""
    W, H = PIP_W * SS, PIP_H * SS
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    cx = W * 0.5
    ground_y = H - _s(56)
    HH = _s(236)
    head_r = HH * 0.5
    leg_len = HH * (1.28 if pose == "float" else 1.4)
    torso_h = HH * 1.1

    hip_y = ground_y - leg_len
    shoulder_y = hip_y - torso_h + _s(22)
    head_cy = shoulder_y - head_r + _s(14)

    stroke_main = _s(13)
    stroke_detail = _s(8.5)
    limb_w = _s(15.5)

    # ---------------- 1. LEGS & SNEAKERS ----------------
    l_hip_x, r_hip_x = cx - _s(40), cx + _s(40)
    if pose == "float":
        l_foot = (cx - _s(78), ground_y - _s(56))
        r_foot = (cx + _s(68), ground_y - _s(22))
        _draw_thick_line(d, _qbezier((l_hip_x, hip_y - _s(12)), (cx - _s(88), hip_y + _s(95)), (l_foot[0], l_foot[1] - _s(18))), limb_w, INK)
        _draw_thick_line(d, _qbezier((r_hip_x, hip_y - _s(12)), (cx + _s(92), hip_y + _s(110)), (r_foot[0], r_foot[1] - _s(18))), limb_w, INK)
        _draw_sneaker(d, l_foot[0] - _s(6), l_foot[1], -1)
        _draw_sneaker(d, r_foot[0] + _s(6), r_foot[1], 1)
    else:
        l_foot = (cx - _s(56), ground_y)
        r_foot = (cx + _s(56), ground_y)
        _draw_thick_line(d, _qbezier((l_hip_x, hip_y - _s(12)), (l_hip_x - _s(14), (hip_y + ground_y) * 0.5), (l_foot[0], l_foot[1] - _s(20))), limb_w, INK)
        _draw_thick_line(d, _qbezier((r_hip_x, hip_y - _s(12)), (r_hip_x + _s(14), (hip_y + ground_y) * 0.5), (r_foot[0], r_foot[1] - _s(20))), limb_w, INK)
        _draw_sneaker(d, l_foot[0] - _s(8), l_foot[1], -1)
        _draw_sneaker(d, r_foot[0] + _s(8), r_foot[1], 1)

    # ---------------- 2. ARMS ----------------
    ruler_overlays = []

    def draw_arm(side: int):
        sx = cx + side * _s(72)
        sy = shoulder_y + _s(38)
        if pose == "float":
            ex, ey = sx + side * _s(86), sy - _s(8)
            hx, hy = sx + side * _s(132), sy - _s(62)
        elif pose == "excited_watch":
            ex, ey = sx + side * _s(78), sy - _s(36)
            hx, hy = sx + side * _s(112), sy - _s(118)
        elif pose == "hands_on_head":
            ex, ey = sx + side * _s(118), sy - _s(86)
            hx, hy = cx + side * (head_r + _s(4)), head_cy - _s(24)
        elif pose == "eyebrow_raised":
            if side == -1:
                ex, ey = sx - _s(54), sy + _s(92)
                hx, hy = cx - _s(12), sy + _s(108)
            else:
                ex, ey = sx + _s(74), sy + _s(26)
                hx, hy = cx + _s(36), head_cy + _s(88)
        elif pose == "hold_rulers":
            ex, ey = sx + side * _s(82), sy + _s(24)
            hx, hy = sx + side * _s(126), sy - _s(34)
        else:
            ex, ey = sx + side * _s(48), sy + _s(96)
            hx, hy = sx + side * _s(56), sy + _s(186)

        pts = _qbezier((sx, sy), (ex, ey), (hx, hy))
        _draw_thick_line(d, pts, limb_w, INK)
        if pose == "hold_rulers":
            if side == -1:
                ruler_overlays.append(_draw_ruler_inch(d, hx, hy))
            else:
                ruler_overlays.append(_draw_ruler_metric(d, hx, hy))
        hr = _s(15)
        d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=INK)

    # Left arm drawn behind torso
    draw_arm(-1)

    # ---------------- 3. MUSTARD-YELLOW HOODIE TORSO ----------------
    t_pts = []
    t_pts.extend(_cbezier((cx - _s(72), shoulder_y + _s(12)), (cx - _s(96), shoulder_y + _s(70)), (cx - _s(102), hip_y - _s(40)), (cx - _s(84), hip_y + _s(8))))
    t_pts.extend(_qbezier((cx - _s(84), hip_y + _s(8)), (cx, hip_y + _s(26)), (cx + _s(84), hip_y + _s(8))))
    t_pts.extend(_cbezier((cx + _s(84), hip_y + _s(8)), (cx + _s(102), hip_y - _s(40)), (cx + _s(96), shoulder_y + _s(70)), (cx + _s(72), shoulder_y + _s(12))))
    t_pts.extend(_qbezier((cx + _s(72), shoulder_y + _s(12)), (cx, shoulder_y - _s(10)), (cx - _s(72), shoulder_y + _s(12))))

    # Base hoodie silhouette with clip mask for crisp shade band + pocket + hem
    torso_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(torso_mask).polygon(t_pts, fill=255)
    torso_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(torso_layer, "RGBA")
    td.rectangle([0, 0, W, H], fill=HOODIE)
    # Shadow crescent left/bottom
    shade_pts = _cbezier((cx - _s(32), shoulder_y - _s(20)), (cx - _s(46), shoulder_y + _s(110)), (cx - _s(30), hip_y - _s(30)), (cx + _s(95), hip_y - _s(28)))
    shade_pts.extend([(cx + _s(115), hip_y + _s(40)), (cx - _s(115), hip_y + _s(40)), (cx - _s(115), shoulder_y - _s(20))])
    td.polygon(shade_pts, fill=HOODIE_SHADE)
    # Inner hem band
    td.rectangle([cx - _s(105), hip_y - _s(14), cx + _s(105), hip_y + _s(40)], fill=HOODIE_INNER)
    _draw_thick_line(td, _qbezier((cx - _s(95), hip_y - _s(14)), (cx, hip_y - _s(2)), (cx + _s(95), hip_y - _s(14))), _s(6), INK)
    # Front kangaroo pocket
    pkt = [(cx - _s(44), hip_y - _s(96)), (cx + _s(44), hip_y - _s(96)), (cx + _s(62), hip_y - _s(26))]
    pkt.extend(_qbezier((cx + _s(62), hip_y - _s(26)), (cx, hip_y - _s(14)), (cx - _s(62), hip_y - _s(26))))
    td.polygon(pkt, fill=HOODIE_SHADE)
    _draw_thick_line(td, pkt + [pkt[0]], _s(6.5), INK)

    img.paste(torso_layer, (0, 0), torso_mask)
    _draw_thick_line(d, t_pts + [t_pts[0]], stroke_main, INK)

    # Hood collar oval
    d.ellipse([cx - _s(68), shoulder_y - _s(16), cx + _s(68), shoulder_y + _s(40)], fill=HOODIE, outline=INK, width=int(_s(10)))
    # Drawstrings
    for side, end_y in ((-1, _s(106)), (1, _s(96))):
        ds = _qbezier((cx + side * _s(18), shoulder_y + _s(26)), (cx + side * _s(24), shoulder_y + _s(68)), (cx + side * _s(19), shoulder_y + end_y))
        _draw_thick_line(d, ds, _s(12.5), INK)
        _draw_thick_line(d, ds, _s(6.5), SOLE)

    # Right arm drawn in front of torso
    draw_arm(1)

    # ---------------- 4. HEAD, EARS & HAIR ----------------
    # Ears
    for side in (-1, 1):
        ex = cx + side * (head_r - _s(2))
        ey = head_cy + _s(6)
        d.ellipse([ex - _s(18), ey - _s(24), ex + _s(18), ey + _s(24)], fill=(SKIN_SHADE if side == -1 else SKIN), outline=INK, width=int(_s(10)))

    # Head shape with crisp soft shade band
    hrx, hry = head_r * 1.03, head_r * 0.96
    head_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(head_mask).ellipse([cx - hrx, head_cy - hry, cx + hrx, head_cy + hry], fill=255)
    head_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(head_layer, "RGBA")
    hd.rectangle([0, 0, W, H], fill=SKIN_SHADE)
    lit_r = head_r * 1.15
    hd.ellipse([cx + _s(38) - lit_r, head_cy - _s(26) - lit_r, cx + _s(38) + lit_r, head_cy - _s(26) + lit_r], fill=SKIN)
    img.paste(head_layer, (0, 0), head_mask)

    # Slightly heavier lower chin line + full head outline
    chin_arc = _poly_arc(cx, head_cy + _s(2), hrx, hry, 42, 168, 22)
    _draw_thick_line(d, chin_arc, stroke_main + _s(3), INK)
    d.ellipse([cx - hrx, head_cy - hry, cx + hrx, head_cy + hry], outline=INK, width=int(stroke_main))

    # Dark side-part espresso hair swoop
    def hp(fx, fy):
        return (cx + head_r * fx, head_cy + head_r * fy)

    hair_pts = []
    hair_pts.extend(_cbezier(hp(-0.88, -0.34), hp(-0.95, -1.12), hp(-0.12, -1.28), hp(0.38, -1.06)))
    hair_pts.extend(_cbezier(hp(0.38, -1.06), hp(0.72, -1.26), hp(0.95, -0.86), hp(0.86, -0.42)))
    hair_pts.extend(_cbezier(hp(0.86, -0.42), hp(0.48, -0.78), hp(0.02, -0.62), hp(-0.36, -0.78)))
    hair_pts.extend(_cbezier(hp(-0.36, -0.78), hp(-0.64, -0.64), hp(-0.76, -0.42), hp(-0.88, -0.34)))
    d.polygon(hair_pts, fill=HAIR)
    hi_pts = _qbezier((cx - _s(26), head_cy - head_r * 0.98), (cx + _s(18), head_cy - head_r * 1.08), (cx + _s(52), head_cy - head_r * 0.90))
    _draw_thick_line(d, hi_pts, _s(7), HAIR_HI)
    _draw_thick_line(d, hair_pts + [hair_pts[0]], _s(10.5), INK)

    # Headset accessory (Scene 2A mission control / launchpad)
    if accessory == "headset":
        band = _poly_arc(cx, head_cy - _s(8), hrx + _s(12), hry + _s(14), 192, 348, 28)
        _draw_thick_line(d, band, _s(14), (42, 48, 66, 255))
        _draw_thick_line(d, band, _s(6), (110, 126, 158, 255))
        for side in (-1, 1):
            cup_x = cx + side * (head_r + _s(6))
            d.rounded_rectangle([cup_x - _s(18), head_cy - _s(26), cup_x + _s(18), head_cy + _s(32)], radius=int(_s(10)), fill=(44, 50, 70, 255), outline=INK, width=int(_s(7)))
        # Mic boom
        mic_pts = _qbezier((cx - head_r - _s(4), head_cy + _s(20)), (cx - head_r * 0.55, head_cy + _s(74)), (cx - _s(28), head_cy + _s(64)))
        _draw_thick_line(d, mic_pts, _s(7), (44, 50, 70, 255))
        d.ellipse([cx - _s(38), head_cy + _s(56), cx - _s(18), head_cy + _s(72)], fill=(30, 34, 48, 255), outline=INK, width=int(_s(4)))

    # ---------------- 5. EYES, OVERSIZED ROUND GLASSES & BROWS ----------------
    eye_y = head_cy - _s(6)
    eye_sep = _s(48)
    glass_r = _s(44)
    glass_pop = -_s(6) if expression == "shocked" else 0
    look_x = _s(9) if expression == "confused" else (_s(5) if expression == "smug" else 0)

    for side in (-1, 1):
        ex = cx + side * eye_sep
        if expression == "laughing":
            _draw_thick_line(d, _poly_arc(ex, eye_y + _s(8), _s(17), _s(16), 205, 335, 16), _s(9.5), INK)
        elif blink:
            _draw_thick_line(d, _qbezier((ex - _s(16), eye_y + _s(2)), (ex, eye_y + _s(9)), (ex + _s(16), eye_y + _s(2))), _s(8.5), INK)
        elif expression in ("shocked", "panicked"):
            d.ellipse([ex - _s(18), eye_y - _s(22), ex + _s(18), eye_y + _s(22)], fill=WHITE, outline=INK, width=int(_s(6)))
            pr = _s(6.5)
            px_off = side * _s(2) if expression == "panicked" else 0
            d.ellipse([ex + px_off - pr, eye_y - pr, ex + px_off + pr, eye_y + pr], fill=INK)
        else:
            rx, ry = _s(10.5), _s(13.5)
            d.ellipse([ex + look_x - rx, eye_y + _s(2) - ry, ex + look_x + rx, eye_y + _s(2) + ry], fill=INK)
            if expression in ("deadpan", "smug"):
                lid_y = eye_y - (_s(2) if expression == "deadpan" else _s(5))
                d.rectangle([ex - _s(22), eye_y - _s(22), ex + _s(22), lid_y], fill=SKIN)
                y_end = lid_y + (side * _s(4) if expression == "smug" else 0)
                _draw_thick_line(d, [(ex - _s(18), lid_y), (ex + _s(18), y_end)], _s(7.5), INK)

    # Round glasses translucent lenses + crisp glare + bold frames
    gy = eye_y + glass_pop
    gl_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gld = ImageDraw.Draw(gl_layer, "RGBA")
    for side in (-1, 1):
        gx = cx + side * eye_sep
        gld.ellipse([gx - glass_r, gy - glass_r, gx + glass_r, gy + glass_r], fill=LENS_FILL)
        _draw_thick_line(gld, [(gx - _s(24), gy - _s(26)), (gx - _s(6), gy - _s(10))], _s(8.5), (255, 255, 255, 160))
        gld.ellipse([gx - glass_r, gy - glass_r, gx + glass_r, gy + glass_r], outline=GLASSES, width=int(_s(10.5)))
    # Bridge & temples
    _draw_thick_line(gld, _qbezier((cx - eye_sep + glass_r - _s(2), gy - _s(2)), (cx, gy - _s(12)), (cx + eye_sep - glass_r + _s(2), gy - _s(2))), _s(9), GLASSES)
    _draw_thick_line(gld, [(cx - eye_sep - glass_r + _s(2), gy - _s(4)), (cx - head_r + _s(2), gy - _s(6))], _s(9), GLASSES)
    _draw_thick_line(gld, [(cx + eye_sep + glass_r - _s(2), gy - _s(4)), (cx + head_r - _s(2), gy - _s(6))], _s(9), GLASSES)
    img.alpha_composite(gl_layer)

    # Brows
    brow_y = gy - glass_r - _s(12)
    for side in (-1, 1):
        bx = cx + side * eye_sep
        if expression == "shocked":
            pts = _qbezier((bx - _s(18), brow_y - _s(8)), (bx, brow_y - _s(26)), (bx + _s(18), brow_y - _s(8)))
        elif expression == "panicked":
            pts = [(bx - _s(16), brow_y + (_s(4) if side == -1 else -_s(10))), (bx + _s(16), brow_y + (-_s(10) if side == -1 else _s(4)))]
        elif expression == "confused" or pose == "eyebrow_raised":
            if side == 1:
                pts = _qbezier((bx - _s(18), brow_y - _s(6)), (bx, brow_y - _s(24)), (bx + _s(18), brow_y - _s(8)))
            else:
                pts = [(bx - _s(16), brow_y + _s(5)), (bx + _s(16), brow_y + _s(3))]
        elif expression == "deadpan":
            pts = [(bx - _s(18), brow_y + _s(6)), (bx + _s(18), brow_y + _s(6))]
        elif expression == "smug":
            pts = [(bx - _s(16), brow_y + (-_s(6) if side == 1 else _s(4))), (bx + _s(16), brow_y + (_s(4) if side == 1 else -_s(4)))]
        elif expression == "laughing":
            pts = _qbezier((bx - _s(16), brow_y - _s(4)), (bx, brow_y - _s(14)), (bx + _s(16), brow_y - _s(4)))
        elif expression == "curious":
            pts = _qbezier((bx - _s(16), brow_y - _s(4)), (bx, brow_y - _s(18)), (bx + _s(18), brow_y - _s(6))) if side == 1 else [(bx - _s(16), brow_y + _s(2)), (bx + _s(16), brow_y + _s(2))]
        else:
            pts = _qbezier((bx - _s(16), brow_y), (bx, brow_y - _s(7)), (bx + _s(16), brow_y))
        _draw_thick_line(d, pts, stroke_detail, INK)

    # Sweat drop when panicked
    if expression == "panicked":
        sx, sy = cx + head_r - _s(18), head_cy - _s(42)
        sw = _cbezier((sx, sy), (sx + _s(14), sy + _s(24)), (sx + _s(14), sy + _s(38)), (sx, sy + _s(38)))
        sw.extend(_cbezier((sx, sy + _s(38)), (sx - _s(14), sy + _s(38)), (sx - _s(14), sy + _s(24)), (sx, sy)))
        d.polygon(sw, fill=SWEAT)
        _draw_thick_line(d, sw, _s(5), INK)

    # ---------------- 6. MOUTH (4 SYNC LEVELS) ----------------
    mx, my = cx, head_cy + _s(56)
    if mouth_level >= 1:
        open_f = {1: 0.32, 2: 0.62, 3: 0.95}[mouth_level]
        mw = _s(16 + open_f * 22)
        mh = _s(10 + open_f * 20)
        if expression in ("shocked", "panicked"):
            d.ellipse([mx - mw * 0.72, my + _s(4) - mh * 0.85, mx + mw * 0.72, my + _s(4) + mh * 0.85], fill=MOUTH_DARK, outline=INK, width=int(stroke_detail))
        else:
            mp = _qbezier((mx - mw, my - _s(4)), (mx, my - _s(8)), (mx + mw, my - _s(4)))
            mp.extend(_cbezier((mx + mw, my - _s(4)), (mx + mw * 0.85, my + mh * 1.1), (mx - mw * 0.85, my + mh * 1.1), (mx - mw, my - _s(4))))
            m_mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m_mask).polygon(mp, fill=255)
            m_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            md = ImageDraw.Draw(m_layer, "RGBA")
            md.rectangle([0, 0, W, H], fill=MOUTH_DARK)
            if mouth_level >= 2:
                md.ellipse([mx - mw * 0.58, my + mh * 0.25, mx + mw * 0.58, my + mh * 1.2], fill=TONGUE)
            img.paste(m_layer, (0, 0), m_mask)
            _draw_thick_line(d, mp, stroke_detail, INK)
    else:
        if expression == "shocked":
            d.ellipse([mx - _s(15), my - _s(15), mx + _s(15), my + _s(23)], fill=MOUTH_DARK, outline=INK, width=int(stroke_detail))
        elif expression == "laughing":
            mp = _qbezier((mx - _s(30), my - _s(4)), (mx, my - _s(2)), (mx + _s(30), my - _s(4)))
            mp.extend(_cbezier((mx + _s(30), my - _s(4)), (mx + _s(24), my + _s(28)), (mx - _s(24), my + _s(28)), (mx - _s(30), my - _s(4))))
            d.polygon(mp, fill=MOUTH_DARK)
            _draw_thick_line(d, mp, stroke_detail, INK)
        elif expression == "smug":
            _draw_thick_line(d, _qbezier((mx - _s(20), my + _s(4)), (mx + _s(6), my + _s(8)), (mx + _s(26), my - _s(8))), stroke_detail, INK)
        elif expression == "panicked":
            _draw_thick_line(d, _cbezier((mx - _s(24), my + _s(6)), (mx - _s(12), my - _s(6)), (mx + _s(12), my + _s(16)), (mx + _s(24), my + _s(2))), stroke_detail, INK)
        elif expression == "confused":
            _draw_thick_line(d, _cbezier((mx - _s(20), my + _s(6)), (mx - _s(6), my - _s(2)), (mx + _s(6), my + _s(10)), (mx + _s(20), my)), stroke_detail, INK)
        elif expression == "deadpan":
            _draw_thick_line(d, [(mx - _s(22), my + _s(4)), (mx + _s(22), my + _s(4))], stroke_detail, INK)
        elif expression == "curious":
            _draw_thick_line(d, _qbezier((mx - _s(12), my + _s(2)), (mx + _s(2), my + _s(8)), (mx + _s(16), my)), stroke_detail, INK)
        else:
            _draw_thick_line(d, _qbezier((mx - _s(20), my), (mx, my + _s(14)), (mx + _s(20), my)), stroke_detail, INK)

    # Paste rulers in front so they pop cleanly
    for rot_img, pos in ruler_overlays:
        img.alpha_composite(rot_img, pos)

    # ---------------- 7. ASTRONAUT HELMET ACCESSORY (SCENE 1) ----------------
    if accessory == "astronaut_helmet":
        hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hld = ImageDraw.Draw(hl, "RGBA")
        br = head_r + _s(54)
        hld.ellipse([cx - br, head_cy - br, cx + br, head_cy + br], fill=None, outline=(225, 240, 255, 245), width=int(_s(10)))
        # Crisp curved glass reflection arcs
        arc1 = _poly_arc(cx, head_cy, br - _s(18), br - _s(18), 208, 252, 20)
        _draw_thick_line(hld, arc1, _s(12), (255, 255, 255, 225))
        arc2 = _poly_arc(cx, head_cy, br - _s(24), br - _s(24), 22, 56, 12)
        _draw_thick_line(hld, arc2, _s(8), (255, 178, 102, 215))
        # Metallic neck ring
        ring_y = shoulder_y + _s(10)
        hld.rounded_rectangle([cx - _s(92), ring_y - _s(16), cx + _s(92), ring_y + _s(20)], radius=int(_s(16)), fill=(192, 200, 214, 255), outline=INK, width=int(_s(8)))
        hld.line([(cx - _s(74), ring_y - _s(6)), (cx + _s(74), ring_y - _s(6))], fill=(240, 246, 255, 220), width=int(_s(4)))
        img.alpha_composite(hl)

    # Downsample cleanly 2x -> 1x LANCZOS for ultra-crisp anti-aliased ink edges
    out = img.resize((PIP_W, PIP_H), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, "PNG")
    return out_path


def _make_card_material(name: str, img_path: str):
    """
    Exact Cycles 2.5D card shader:
    - Image CLIP alpha -> Math(GREATER_THAN, 0.15) -> MixShader(Transparent, PrincipledBSDF roughness=0.90)
    - Real 3D lights illuminate Pip AND Pip casts a true soft 3D shadow with ZERO box artifact!
    """
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (420, 0)
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (120, 140)
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, -120)
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-360, -20)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.extension = "CLIP"
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    gt = nt.nodes.new("ShaderNodeMath")
    gt.location = (-80, 160)
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.15
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], mix.inputs["Fac"])

    return mat


def place_pip_2d_card(
    name: str,
    cache_dir: Path,
    location=(0.0, 0.0, 0.0),
    height: float = 1.65,
    camera_loc=(0.0, -4.0, 1.4),
    expression: str = "neutral",
    pose: str = "default",
    accessory: str = "none",
    f_start: int = 1,
    f_end: int = 90,
    mouth_env: list[float] | None = None,
    float_bob: bool = False,
):
    """
    Generate crisp 2D Pip sprite variants (mouth 0..3 + blink) and mount them on
    alpha-clipped, 3D-lit, shadow-casting planes inside Blender Cycles.
    """
    import bpy

    aspect = PIP_W / float(PIP_H)
    card_w = height * aspect
    card_h = height

    root = bpy.data.objects.new(name, None)
    root.location = location
    # Face camera horizontally (never edge-on)
    dx = camera_loc[0] - location[0]
    dy = camera_loc[1] - location[1]
    root.rotation_euler = (0.0, 0.0, math.atan2(dx, -dy))
    bpy.context.scene.collection.objects.link(root)

    tag = f"{name}_{expression}_{pose}_{accessory}"
    variant_specs = [
        ("m0", 0, False),
        ("m1", 1, False),
        ("m2", 2, False),
        ("m3", 3, False),
        ("blink", 0, True),
    ]
    planes = {}
    for key, ml, blk in variant_specs:
        png = cache_dir / f"{tag}_{key}.png"
        if not png.exists():
            render_pip_png(png, expression=expression, pose=pose, accessory=accessory, mouth_level=ml, blink=blk)

        # Build quad facing -Y with bottom centered at local (0, 0, 0)
        hw = card_w * 0.5
        verts = [
            (-hw, 0.0, 0.0),
            (hw, 0.0, 0.0),
            (hw, 0.0, card_h),
            (-hw, 0.0, card_h),
        ]
        faces = [(0, 1, 2, 3)]
        mesh = bpy.data.meshes.new(f"{tag}_{key}_mesh")
        mesh.from_pydata(verts, [], faces)
        uv_layer = mesh.uv_layers.new(name="UVMap")
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for i, uv in enumerate(uvs):
            uv_layer.data[i].uv = uv
        mesh.update()

        obj = bpy.data.objects.new(f"{tag}_{key}", mesh)
        obj.parent = root
        obj.data.materials.append(_make_card_material(f"Mat_{tag}_{key}", str(png)))
        bpy.context.scene.collection.objects.link(obj)
        planes[key] = obj

    # Keyframe mouth lip-sync + natural blinking
    mouth_env = mouth_env or []
    prev_active = None
    for f in range(f_start, f_end + 1):
        # Blink every ~55 frames for 3 frames
        mod = (f - f_start + 18) % 58
        if 0 <= mod <= 2:
            active = "blink"
        else:
            amp = mouth_env[f - 1] if 0 <= (f - 1) < len(mouth_env) else 0.0
            if amp < 0.14:
                active = "m0"
            elif amp < 0.36:
                active = "m1"
            elif amp < 0.65:
                active = "m2"
            else:
                active = "m3"

        if active != prev_active or f == f_start or f == f_end:
            for k, obj in planes.items():
                hidden = (k != active)
                obj.hide_render = hidden
                obj.hide_viewport = hidden
                obj.keyframe_insert("hide_render", frame=f)
                obj.keyframe_insert("hide_viewport", frame=f)
            prev_active = active

    # Gentle living breath / zero-G float bob
    base_z = location[2]
    step = max(1, (f_end - f_start) // 14)
    frames = sorted(set(list(range(f_start, f_end + 1, step)) + [f_start, f_end]))
    for f in frames:
        t = (f - f_start) / 30.0
        if float_bob:
            root.location = (location[0], location[1], base_z + math.sin(t * 2.1) * 0.07)
            root.rotation_euler = (0.0, math.sin(t * 1.4) * 0.08, math.atan2(dx, -dy))
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)
        else:
            sz = 1.0 + math.sin(t * 3.0) * 0.012
            root.scale = (1.0, 1.0, sz)
            root.keyframe_insert("scale", frame=f)

    return root
