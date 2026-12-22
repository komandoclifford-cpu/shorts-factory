"""
EP003 ("NASA's $125M Math Mistake") — 16 Distinct Cycles 3D Shots Across 13 Sentences.
Permanent studio standard:
- Matte/satin PBR materials (roughness 0.55–0.85) + Cycles AO
- Soft AREA key lights + cool blue-purple fill/rim (deep night-blue spotlight in Scene 10)
- Ultra-crisp 2.5D Pip cards (lit by real 3D lights + casting soft 3D shadows)
- PIL-rendered crisp 3D monitor graphics (LB, N, telemetry, flatline, equations) & ruler textures
- Framing safety: upper 12%-26% clean for bold 2D callout text, bottom 22% clean for captions
"""

import math
import random
from pathlib import Path

import bpy
from PIL import Image, ImageDraw, ImageFont

from .camera_and_lighting import animate_camera_move, create_camera, setup_lighting
from .materials import make_emissive, make_glass, make_image_emissive_mat, make_image_matte_mat, make_pbr, make_wood_mat
from .pip_2d_card import place_pip_2d_card


def _tex_dir(ep_dir: Path) -> Path:
    d = ep_dir / "qa_frames_3d" / "tex_cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load_font(size: int):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _ensure_textures(tex_dir: Path) -> dict[str, str]:
    """Generate crisp PIL textures for 3D monitors, chalkboards, and rulers."""
    paths = {}

    def make_monitor(key, bg, border, title, big_text, big_color, sub_text=""):
        fp = tex_dir / f"{key}.png"
        if not fp.exists():
            w, h = 640, 420
            im = Image.new("RGB", (w, h), bg)
            d = ImageDraw.Draw(im)
            d.rounded_rectangle([14, 14, w - 14, h - 14], radius=18, outline=border, width=10)
            if title:
                d.text((w // 2, 54), title, fill=border, font=_load_font(34), anchor="mm")
            d.text((w // 2, h // 2 + 12), big_text, fill=big_color, font=_load_font(172 if len(big_text) <= 2 else 74), anchor="mm")
            if sub_text:
                d.text((w // 2, h - 56), sub_text, fill=(215, 228, 244), font=_load_font(28), anchor="mm")
            im.save(fp, "PNG")
        paths[key] = str(fp)

    make_monitor("mon_lb", (32, 10, 12), (255, 82, 82), "THRUSTER INPUT", "LB", (255, 92, 92), "POUND-FORCE (IMPERIAL)")
    make_monitor("mon_n", (8, 24, 38), (78, 228, 255), "NASA NAV TEAM", "N", (88, 236, 255), "NEWTON (METRIC)")

    # Telemetry monitor for Mission Control
    fp_tel = tex_dir / "mon_telemetry.png"
    if not fp_tel.exists():
        w, h = 640, 420
        im = Image.new("RGB", (w, h), (10, 22, 42))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([12, 12, w - 12, h - 12], radius=16, outline=(74, 188, 255), width=8)
        for gx in range(50, w - 30, 60):
            d.line([(gx, 80), (gx, h - 40)], fill=(20, 48, 82), width=2)
        for gy in range(80, h - 30, 50):
            d.line([(40, gy), (w - 40, gy)], fill=(20, 48, 82), width=2)
        pts = [(48 + i * 32, 260 - int(math.sin(i * 0.55) * 70 + i * 4)) for i in range(17)]
        d.line(pts, fill=(84, 240, 168), width=7)
        d.text((w // 2, 48), "ORBIT TELEMETRY", fill=(140, 220, 255), font=_load_font(34), anchor="mm")
        im.save(fp_tel, "PNG")
    paths["mon_telemetry"] = str(fp_tel)

    # Flatline radio screen (Scene 6B)
    fp_flat = tex_dir / "mon_flatline.png"
    if not fp_flat.exists():
        w, h = 640, 420
        im = Image.new("RGB", (w, h), (22, 10, 14))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([12, 12, w - 12, h - 12], radius=16, outline=(255, 72, 72), width=8)
        for gx in range(50, w - 30, 60):
            d.line([(gx, 80), (gx, h - 40)], fill=(54, 20, 28), width=2)
        d.line([(40, 220), (w - 40, 220)], fill=(255, 74, 74), width=10)
        d.text((w // 2, 52), "RADIO CARRIER", fill=(255, 110, 110), font=_load_font(34), anchor="mm")
        d.text((w // 2, 330), "NO SIGNAL", fill=(255, 82, 82), font=_load_font(56), anchor="mm")
        im.save(fp_flat, "PNG")
    paths["mon_flatline"] = str(fp_flat)

    # Chalkboard equations (Scene 9)
    fp_cb = tex_dir / "chalkboard.png"
    if not fp_cb.exists():
        w, h = 800, 480
        im = Image.new("RGB", (w, h), (28, 46, 40))
        d = ImageDraw.Draw(im)
        d.rectangle([8, 8, w - 8, h - 8], outline=(112, 76, 44), width=16)
        f1 = _load_font(42)
        f2 = _load_font(32)
        d.text((70, 90), "1 lbf  =  4.448 N", fill=(235, 240, 232), font=f1)
        d.text((70, 175), "F = m * a", fill=(215, 230, 220), font=f2)
        d.text((70, 245), "dV = ???   [ERR]", fill=(255, 130, 120), font=f2)
        d.text((70, 325), "MARS ALT: -100 MI", fill=(255, 214, 92), font=f2)
        im.save(fp_cb, "PNG")
    paths["chalkboard"] = str(fp_cb)

    # Yellow wooden Inch ruler texture (Scene 10)
    fp_in = tex_dir / "ruler_inch.png"
    if not fp_in.exists():
        w, h = 1024, 200
        im = Image.new("RGB", (w, h), (238, 192, 62))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w - 1, h - 1], outline=(146, 102, 22), width=6)
        f_num = _load_font(44)
        for inch in range(0, 7):
            x = int(52 + inch * 152)
            d.line([(x, 0), (x, 96)], fill=(28, 22, 16), width=7)
            if inch > 0:
                d.text((x, 128), str(inch), fill=(28, 22, 16), font=f_num, anchor="mm")
            if inch < 6:
                for sub in range(1, 4):
                    sx = int(x + sub * (152 / 4.0))
                    ln = 64 if sub == 2 else 42
                    d.line([(sx, 0), (sx, ln)], fill=(42, 34, 24), width=4)
        d.text((w - 86, 146), "INCH", fill=(110, 42, 16), font=_load_font(34), anchor="mm")
        im.save(fp_in, "PNG")
    paths["ruler_inch"] = str(fp_in)

    # Sleek steel-blue Metric ruler texture (Scene 10)
    fp_cm = tex_dir / "ruler_metric.png"
    if not fp_cm.exists():
        w, h = 1024, 200
        im = Image.new("RGB", (w, h), (96, 162, 214))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w - 1, h - 1], outline=(40, 78, 118), width=6)
        f_num = _load_font(38)
        for cm in range(0, 16):
            x = int(42 + cm * 62)
            d.line([(x, 0), (x, 86)], fill=(14, 28, 46), width=5)
            if cm in (0, 5, 10, 15):
                d.text((x, 126), str(cm), fill=(14, 28, 46), font=f_num, anchor="mm")
            if cm < 15:
                mx = int(x + 31)
                d.line([(mx, 0), (mx, 50)], fill=(20, 38, 60), width=3)
        d.text((w - 78, 152), "CM", fill=(12, 30, 56), font=_load_font(36), anchor="mm")
        im.save(fp_cm, "PNG")
    paths["ruler_metric"] = str(fp_cm)

    return paths


def _box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0.0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def _cyl(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), segs=28, mat=None, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def _cone(name, r1, r2, depth, loc=(0, 0, 0), rot=(0, 0, 0), segs=28, mat=None, parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def _sphere(name, radius, loc=(0, 0, 0), segs=32, rings=20, mat=None, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def _uv_plane(name, w, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None):
    hw, hh = w * 0.5, h * 0.5
    verts = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    uvl = mesh.uv_layers.new(name="UVMap")
    for i, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uvl.data[i].uv = uv
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    o.location = loc
    o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def _add_starfield(count=65, dist_min=11.0, dist_max=22.0, seed=7):
    rng = random.Random(seed)
    m_star = make_emissive("StarWhite", "#EBF4FF", strength=3.6)
    m_warm = make_emissive("StarWarm", "#FFE0B0", strength=2.8)
    for i in range(count):
        x = rng.uniform(-9.0, 9.0)
        y = rng.uniform(dist_min, dist_max)
        z = rng.uniform(-6.0, 10.5)
        r = rng.uniform(0.035, 0.085)
        _sphere(f"Star_{i}", r, (x, y, z), segs=8, rings=6, mat=(m_warm if i % 5 == 0 else m_star))


def _build_mars(name="Mars", loc=(1.4, 5.2, -0.6), radius=2.9, dark_side=False, glow_rim=True):
    m_mars = make_pbr(
        f"{name}_Mat",
        "#C24E2A" if not dark_side else "#7B2D19",
        roughness=0.84,
        noise_scale=2.2,
        noise_bump=0.22,
        color_var=0.26,
        rim_glow_hex=("#FF6A2B" if glow_rim else None),
        rim_glow_strength=((2.4 if not dark_side else 1.8) if glow_rim else 0.0),
    )
    mars = _sphere(name, radius, loc=loc, segs=48, rings=32, mat=m_mars)
    return mars


def _build_spacecraft(name="Orbiter", loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, solar_open=1.0, fiery_tail=False):
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)

    m_foil = make_pbr("CraftGold", "#D4A346", roughness=0.42, metallic=0.72, use_ao=False)
    m_body = make_pbr("CraftMetal", "#C6CEDB", roughness=0.48, metallic=0.62, use_ao=False)
    m_dark = make_pbr("CraftDark", "#2E3646", roughness=0.65, metallic=0.35)
    m_solar = make_pbr("CraftSolar", "#1D4E9C", roughness=0.38, metallic=0.45, color_var=0.10, noise_scale=8.0, use_ao=False)
    m_frame = make_pbr("CraftFrame", "#8A95A8", roughness=0.55, metallic=0.55, use_ao=False)
    m_lens = make_emissive("CamLensCyan", "#58E0FF", strength=3.2)

    # Core octagonal bus + thermal gold foil section
    _box(f"{name}_Bus", (0.72, 0.72, 0.85), (0, 0, 0), mat=m_body, bevel=0.05, parent=root)
    _box(f"{name}_Foil", (0.76, 0.76, 0.34), (0, 0, -0.18), mat=m_foil, bevel=0.04, parent=root)
    # High-gain radar dish
    _cone(f"{name}_Dish", 0.56, 0.08, 0.22, (0, -0.48, 0.22), rot=(math.radians(82), 0, 0), mat=m_body, parent=root)
    _cyl(f"{name}_Feed", 0.03, 0.32, (0, -0.66, 0.24), rot=(math.radians(82), 0, 0), mat=m_dark, parent=root)
    # Camera housing & glowing cyan lens
    _cyl(f"{name}_CamBarrel", 0.14, 0.22, (-0.28, -0.34, -0.05), rot=(math.radians(90), 0, 0), mat=m_dark, parent=root)
    _sphere(f"{name}_CamLens", 0.10, (-0.28, -0.44, -0.05), segs=16, rings=12, mat=m_lens, parent=root)
    # Rear thruster nozzle
    _cone(f"{name}_Nozzle", 0.18, 0.10, 0.28, (0, 0.42, -0.26), rot=(math.radians(-90), 0, 0), mat=m_dark, parent=root)

    # Hinged solar wing
    wing_piv = bpy.data.objects.new(f"{name}_WingPivot", None)
    wing_piv.location = (0.38, 0.0, 0.05)
    wing_piv.parent = root
    bpy.context.scene.collection.objects.link(wing_piv)
    _box(f"{name}_WingFrame", (1.68, 0.04, 0.68), (0.90, 0, 0), mat=m_frame, bevel=0.01, parent=wing_piv)
    _box(f"{name}_WingCells", (1.58, 0.055, 0.60), (0.90, 0, 0), mat=m_solar, parent=wing_piv)
    # Counter-wing / antenna boom
    wing_l = bpy.data.objects.new(f"{name}_WingLPivot", None)
    wing_l.location = (-0.38, 0.0, 0.05)
    wing_l.parent = root
    bpy.context.scene.collection.objects.link(wing_l)
    _box(f"{name}_WingLFrame", (1.18, 0.04, 0.52), (-0.65, 0, 0), mat=m_frame, bevel=0.01, parent=wing_l)
    _box(f"{name}_WingLCells", (1.08, 0.055, 0.44), (-0.65, 0, 0), mat=m_solar, parent=wing_l)

    ang_closed = (1.0 - solar_open) * 1.35
    wing_piv.rotation_euler = (0, ang_closed, 0)
    wing_l.rotation_euler = (0, -ang_closed, 0)

    if fiery_tail:
        m_flame = make_emissive("TailFlame", "#FF6E22", strength=5.8)
        m_core = make_emissive("TailCore", "#FFE066", strength=7.5)
        _cone(f"{name}_FlameOuter", 0.34, 0.04, 1.55, (0, 1.02, 0.16), rot=(math.radians(96), 0, 0), mat=m_flame, parent=root)
        _cone(f"{name}_FlameInner", 0.18, 0.03, 0.95, (0, 0.78, 0.12), rot=(math.radians(96), 0, 0), mat=m_core, parent=root)
        rng = random.Random(19)
        for i in range(10):
            _sphere(
                f"{name}_Spark_{i}",
                rng.uniform(0.035, 0.08),
                (rng.uniform(-0.32, 0.32), rng.uniform(0.7, 2.2), rng.uniform(-0.18, 0.55)),
                segs=10, rings=8,
                mat=(m_core if i % 2 == 0 else m_flame),
                parent=root,
            )

    return {"root": root, "wing_r": wing_piv, "wing_l": wing_l}


def _build_desk_base(name="Desk", color_a="#6B472D", color_b="#462D1C", y=0.2):
    m_wood = make_wood_mat(f"{name}_Wood", color_a, color_b, roughness=0.68)
    m_leg = make_pbr(f"{name}_Leg", "#2A303E", roughness=0.72)
    _box(f"{name}_Top", (3.6, 1.85, 0.14), (0, y, 0.93), mat=m_wood, bevel=0.025)
    for sx in (-1.55, 1.55):
        for sy in (y - 0.72, y + 0.72):
            _box(f"{name}_Leg_{sx}_{sy}", (0.12, 0.12, 0.88), (sx, sy, 0.44), mat=m_leg)


def _build_monitor_prop(name, tex_path, loc, rot_z=0.0, width=1.18, height=0.78, bezel="#262C38"):
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    bpy.context.scene.collection.objects.link(root)

    m_bezel = make_pbr(f"{name}_Bezel", bezel, roughness=0.62)
    m_screen = make_image_emissive_mat(f"{name}_Screen", tex_path, emit_strength=2.3, roughness=0.55)
    _box(f"{name}_Frame", (width + 0.10, 0.10, height + 0.10), (0, 0, 0), mat=m_bezel, bevel=0.02, parent=root)
    _uv_plane(f"{name}_Disp", width, height, (0, -0.056, 0), mat=m_screen, parent=root)
    _box(f"{name}_Stand", (0.14, 0.14, 0.28), (0, 0.04, -height * 0.5 - 0.14), mat=m_bezel, parent=root)
    _box(f"{name}_Base", (0.48, 0.34, 0.05), (0, 0.04, -height * 0.5 - 0.28), mat=m_bezel, bevel=0.01, parent=root)
    return root


def build_ep003_shot(shot_name: str, f_start: int, f_end: int, meta: dict, ep_dir: Path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = f_start
    scene.frame_end = f_end
    mouth_env = meta.get("mouthEnvelope", [])
    tdir = _tex_dir(ep_dir)
    tex = _ensure_textures(tdir)
    pip_cache = tdir / "pip"
    pip_cache.mkdir(parents=True, exist_ok=True)

    # ---------------- SHOT 1A (Scene 1A): Wide Hook — Fiery Spacecraft + Mars + Pip Astronaut ----------------
    if shot_name == "s01a_hook_space":
        _add_starfield(65, 11, 22, seed=1)
        _build_mars("Mars", loc=(1.35, 5.4, -0.55), radius=2.95)
        craft = _build_spacecraft("Orbiter", loc=(0.28, 0.9, 1.32), rot=(-0.22, 0.35, -1.95), scale=0.72, fiery_tail=True)
        root = craft["root"]
        root.keyframe_insert("location", frame=f_start)
        root.location = (0.48, 1.05, 0.92)
        root.keyframe_insert("location", frame=f_end)

        cam_s, cam_e = (0.0, -4.45, 1.05), (0.06, -3.95, 1.04)
        place_pip_2d_card(
            "PipS1A", pip_cache, location=(-0.72, -0.65, -0.02), height=1.68,
            camera_loc=cam_s, expression="shocked", pose="float", accessory="astronaut_helmet",
            f_start=f_start, f_end=f_end, mouth_env=mouth_env, float_bob=True,
        )
        setup_lighting(scene, "space_mars", hero_target=(0.0, 0.2, 0.95))
        cam, aim = create_camera(cam_s, (0.05, 0.4, 1.15), lens_mm=30.0, fstop=4.0, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, cam_s, cam_e, (0.05, 0.4, 1.15), (0.10, 0.4, 1.08))

    # ---------------- SHOT 1B (Scene 1B): Tight Angle Cut — Shocked Astronaut Pip + Closer Fiery Plunge ----------------
    elif shot_name == "s01b_hook_mistake":
        _add_starfield(65, 11, 22, seed=1)
        _build_mars("MarsClose", loc=(1.55, 4.9, -0.65), radius=3.15)
        craft = _build_spacecraft("OrbiterClose", loc=(0.45, 0.78, 1.12), rot=(-0.25, 0.40, -1.85), scale=0.74, fiery_tail=True)
        craft["root"].keyframe_insert("location", frame=f_start)
        craft["root"].location = (0.68, 1.10, 0.65)
        craft["root"].keyframe_insert("location", frame=f_end)

        cam_s, cam_e = (-0.52, -3.18, 1.12), (-0.30, -2.78, 1.08)
        place_pip_2d_card(
            "PipS1B", pip_cache, location=(-0.58, -0.45, -0.02), height=1.68,
            camera_loc=cam_s, expression="panicked", pose="float", accessory="astronaut_helmet",
            f_start=f_start, f_end=f_end, mouth_env=mouth_env, float_bob=True,
        )
        setup_lighting(scene, "space_mars", hero_target=(-0.35, -0.1, 1.02))
        cam, aim = create_camera(cam_s, (-0.15, 0.3, 1.06), lens_mm=33.0, fstop=3.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, cam_s, cam_e, (-0.15, 0.3, 1.06), (-0.08, 0.35, 1.02))

    # ---------------- SHOT 2 (Scene 2A): Low-Angle Sunlit Launchpad + Rocket + Pip Headset ----------------
    elif shot_name == "s02a_launchpad":
        m_ground = make_pbr("PadGround", "#7F8B78", roughness=0.84, noise_scale=3.0, color_var=0.14)
        m_pad = make_pbr("PadConc", "#9CA3AD", roughness=0.80, noise_scale=5.0, noise_bump=0.06)
        m_tower = make_pbr("PadTower", "#B84735", roughness=0.68)
        m_rocket = make_pbr("RocketWhite", "#EEF1F6", roughness=0.58)
        m_stripe = make_pbr("RocketRed", "#D83C32", roughness=0.58)
        m_smoke = make_pbr("SmokeCloud", "#F2EFEA", roughness=0.88, noise_scale=3.0, color_var=0.08)
        m_flame = make_emissive("RocketFlame", "#FF8C2A", strength=6.5)

        _box("Ground", (24, 24, 0.2), (0, 2, -0.1), mat=m_ground)
        _box("PadSlab", (5.5, 4.5, 0.35), (0.4, 1.8, 0.17), mat=m_pad, bevel=0.04)
        _box("Tower", (0.55, 0.55, 5.4), (-0.85, 2.2, 2.7), mat=m_tower)
        for z in (1.4, 2.8, 4.2):
            _box(f"Arm_{z}", (1.1, 0.18, 0.14), (-0.15, 2.2, z), mat=m_tower)

        r_piv = bpy.data.objects.new("Rocket", None)
        r_piv.location = (0.65, 2.0, 0.95)
        bpy.context.scene.collection.objects.link(r_piv)
        _cyl("RBody", 0.38, 3.0, (0, 0, 1.5), mat=m_rocket, parent=r_piv)
        _cyl("RStripe", 0.39, 0.45, (0, 0, 2.2), mat=m_stripe, parent=r_piv)
        _cone("RNose", 0.38, 0.03, 0.95, (0, 0, 3.46), mat=m_rocket, parent=r_piv)
        for i in range(3):
            a = i * 2.094
            _box(f"Fin_{i}", (0.52, 0.08, 0.65), (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.32), rot=(0, 0, a), mat=m_stripe, parent=r_piv)
        _cone("Flame", 0.34, 0.05, 1.35, (0, 0, -0.68), rot=(math.pi, 0, 0), mat=m_flame, parent=r_piv)

        r_piv.keyframe_insert("location", frame=f_start)
        r_piv.location = (0.65, 2.0, 2.65)
        r_piv.keyframe_insert("location", frame=f_end)

        for i, (cx, cy, cz, cr) in enumerate([
            (0.2, 1.6, 0.52, 0.65), (1.1, 1.8, 0.48, 0.72), (0.65, 2.4, 0.65, 0.85),
            (-0.2, 2.2, 0.44, 0.56), (1.5, 2.3, 0.55, 0.62), (0.68, 1.3, 0.42, 0.54),
        ]):
            _sphere(f"Cloud_{i}", cr, (cx, cy, cz), segs=18, rings=14, mat=m_smoke)

        cam_s, cam_e = (-0.22, -4.85, 1.02), (-0.12, -4.25, 1.12)
        place_pip_2d_card(
            "PipS2A", pip_cache, location=(-0.58, -0.58, 0.0), height=1.56,
            camera_loc=cam_s, expression="laughing", pose="excited_watch", accessory="headset",
            f_start=f_start, f_end=f_end, mouth_env=mouth_env,
        )
        setup_lighting(scene, "warm_day", hero_target=(0.1, 1.2, 1.8))
        cam, aim = create_camera(cam_s, (0.18, 1.5, 2.05), lens_mm=28.0, fstop=4.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, cam_s, cam_e, (0.18, 1.5, 2.05), (0.28, 1.7, 2.45))

    # ---------------- SHOT 3 (Scene 2B): High-Angle Sky Tracking Rocket Toward Distant Mars ----------------
    elif shot_name == "s02b_sky_track":
        m_cloud = make_pbr("SkyCloud", "#F4F6FA", roughness=0.86)
        m_rocket = make_pbr("RocketW", "#F0F3F8", roughness=0.56)
        m_red = make_pbr("RocketR", "#DC3E34", roughness=0.56)
        m_flame = make_emissive("RFlame", "#FF9A32", strength=7.0)
        _build_mars("DistantMars", loc=(0.8, 11.5, 6.2), radius=1.25, glow_rim=True)

        # Scattered fluffy clouds passed by rocket
        for i, (cx, cy, cz, cr) in enumerate([
            (-1.6, 2.6, 0.5, 0.95), (1.7, 3.2, 0.9, 1.05), (-1.2, 4.4, 2.2, 0.85), (1.5, 5.1, 2.8, 0.92),
        ]):
            _sphere(f"SCloud_{i}", cr, (cx, cy, cz), segs=18, rings=12, mat=m_cloud)

        r_piv = bpy.data.objects.new("RocketSky", None)
        r_piv.location = (-0.35, 1.5, 0.35)
        r_piv.rotation_euler = (math.radians(-38), math.radians(18), 0)
        bpy.context.scene.collection.objects.link(r_piv)
        _cyl("RSBody", 0.24, 1.8, (0, 0, 0.9), mat=m_rocket, parent=r_piv)
        _cone("RSNose", 0.24, 0.02, 0.65, (0, 0, 2.1), mat=m_red, parent=r_piv)
        _cone("RSFlame", 0.22, 0.04, 1.45, (0, 0, -0.72), rot=(math.pi, 0, 0), mat=m_flame, parent=r_piv)
        r_piv.keyframe_insert("location", frame=f_start)
        r_piv.location = (0.35, 5.2, 3.65)
        r_piv.keyframe_insert("location", frame=f_end)

        setup_lighting(scene, "warm_day", hero_target=(0.0, 3.0, 2.2))
        cam, aim = create_camera((-0.8, -2.5, -0.6), (0.0, 2.8, 2.2), lens_mm=28.0, fstop=4.5, dof=False)
        animate_camera_move(cam, aim, f_start, f_end, (-0.8, -2.5, -0.6), (-0.4, -1.8, 0.2), (0.0, 2.8, 2.2), (0.45, 5.6, 4.1))

    # ---------------- SHOT 4 (Scene 3): Clean Sunlit Space — Solar Panels Unfold ----------------
    elif shot_name == "s03_solar_unfold":
        _add_starfield(70, 10, 22, seed=3)
        craft = _build_spacecraft("OrbiterUnfold", loc=(0, 0.5, 0.95), rot=(0.24, 0.14, -0.35), scale=0.95, solar_open=0.1)
        for piv, sign in ((craft["wing_r"], 1.0), (craft["wing_l"], -1.0)):
            piv.rotation_euler = (0, sign * 1.25, 0)
            piv.keyframe_insert("rotation_euler", frame=f_start)
            piv.rotation_euler = (0, 0.0, 0)
            piv.keyframe_insert("rotation_euler", frame=f_end)

        setup_lighting(scene, "space_sunlit", hero_target=(0, 0.5, 0.95))
        cam, aim = create_camera((-1.15, -3.95, 1.45), (0.0, 0.5, 0.95), lens_mm=34.0, fstop=4.0, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-1.15, -3.95, 1.45), (0.85, -3.55, 1.25), (0.0, 0.5, 0.95), (0.0, 0.5, 0.95), orbit_deg=14.0)

    # ---------------- SHOT 5 (Scene 4): Tight Inspection — Camera, Dish & Cyan Thruster Puffs ----------------
    elif shot_name == "s04_inspection":
        _add_starfield(55, 9, 18, seed=4)
        craft = _build_spacecraft("OrbiterInspect", loc=(0.0, 0.4, 0.85), rot=(0.18, -0.10, 0.25), scale=1.18, solar_open=1.0)
        m_puff = make_emissive("CyanPuff", "#4CEBFF", strength=5.0)
        for i in range(4):
            pf = _cone(f"Puff_{i}", 0.16 + i * 0.03, 0.04, 0.55, (0, 0.95 + i * 0.12, 0.48), rot=(math.radians(-90), 0, 0), mat=m_puff, parent=craft["root"])
            t0 = f_start + int((f_end - f_start) * (0.2 + i * 0.16))
            pf.scale = (0.02, 0.02, 0.02)
            pf.keyframe_insert("scale", frame=max(f_start, t0 - 2))
            pf.scale = (1.15, 1.15, 1.15)
            pf.keyframe_insert("scale", frame=min(f_end, t0 + 3))
            pf.scale = (0.02, 0.02, 0.02)
            pf.keyframe_insert("scale", frame=min(f_end, t0 + 10))

        setup_lighting(scene, "space_sunlit", hero_target=(0.0, 0.3, 0.72))
        cam, aim = create_camera((-1.85, -3.85, 1.22), (-0.12, 0.15, 0.95), lens_mm=34.0, fstop=3.4, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-1.85, -3.85, 1.22), (1.35, -3.55, 1.05), (-0.12, 0.15, 0.95), (0.08, 0.55, 0.85))

    # ---------------- SHOT 6 (Scene 5): Moody Dark Shadow Side of Mars ----------------
    elif shot_name == "s05_mars_shadow":
        _add_starfield(65, 11, 22, seed=5)
        _build_mars("DarkMars", loc=(0.55, 4.2, -0.35), radius=3.15, dark_side=True, glow_rim=True)
        setup_lighting(scene, "space_dark_mars", hero_target=(0.4, 2.5, 0.2))
        cam, aim = create_camera((-0.45, -4.6, 0.65), (0.25, 3.6, 0.15), lens_mm=32.0, fstop=4.5, dof=False)
        animate_camera_move(cam, aim, f_start, f_end, (-0.45, -4.6, 0.65), (-0.18, -3.55, 0.45), (0.25, 3.6, 0.15), (0.35, 3.6, 0.05))

    # ---------------- SHOT 7 (Scene 6A): Satellite Swoops Behind Mars With Green Radio Beam ----------------
    elif shot_name == "s06a_orbit_beam":
        _add_starfield(60, 12, 22, seed=6)
        _build_mars("MarsOrbit", loc=(0.75, 4.2, -0.25), radius=2.35, dark_side=True)
        craft = _build_spacecraft("OrbiterSwoop", loc=(-1.35, 1.8, 0.95), rot=(0.2, 0.15, -0.3), scale=0.58)
        m_beam = make_emissive("GreenBeam", "#44FF88", strength=5.0)
        beam = _cyl("RadioBeam", 0.032, 3.8, (-1.1, -0.4, 0.85), rot=(math.radians(90), 0, math.radians(-18)), mat=m_beam)

        craft["root"].keyframe_insert("location", frame=f_start)
        craft["root"].location = (0.35, 3.8, 1.05)
        craft["root"].keyframe_insert("location", frame=f_end)

        beam.keyframe_insert("location", frame=f_start)
        beam.location = (-0.25, -0.1, 0.92)
        beam.keyframe_insert("location", frame=f_end)

        setup_lighting(scene, "space_dark_mars", hero_target=(0.0, 1.8, 0.7))
        cam, aim = create_camera((-0.45, -4.9, 1.15), (0.15, 2.2, 0.65), lens_mm=30.0, fstop=4.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.45, -4.9, 1.15), (-0.15, -4.25, 1.08), (0.15, 2.2, 0.65), (0.35, 2.4, 0.65))

    # ---------------- SHOT 8 (Scene 6B): Close-up Green Radio Wave Snaps to Red Flatline ----------------
    elif shot_name == "s06b_signal_flatline":
        m_bg = make_pbr("FlatBG", "#121520", roughness=0.80)
        _box("BackWall", (12, 0.2, 12), (0, 2.2, 1.2), mat=m_bg)
        _build_monitor_prop("FlatMonitor", tex["mon_flatline"], (0.0, 0.45, 0.88), width=1.82, height=1.20, bezel="#222630")
        m_spark = make_emissive("RedSpark", "#FF4A3D", strength=6.5)
        for i in range(8):
            ang = i * (math.pi * 2 / 8.0)
            sp = _sphere(f"Spk_{i}", 0.045, (0.0, 0.28, 0.88), segs=8, rings=6, mat=m_spark)
            sp.keyframe_insert("location", frame=f_start)
            sp.location = (math.cos(ang) * 0.65, 0.18, 0.88 + math.sin(ang) * 0.45)
            sp.keyframe_insert("location", frame=min(f_end, f_start + 12))
            sp.scale = (0.05, 0.05, 0.05)
            sp.keyframe_insert("scale", frame=min(f_end, f_start + 18))

        setup_lighting(scene, "moody_dim", hero_target=(0.0, 0.4, 0.88))
        cam, aim = create_camera((0.0, -4.15, 0.95), (0.0, 0.45, 0.95), lens_mm=34.0, fstop=3.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (0.0, -4.15, 0.95), (0.0, -3.55, 0.95), (0.0, 0.45, 0.95), (0.0, 0.45, 0.95), shake_at_frame=f_start + 3, shake_amp=0.07)

    # ---------------- SHOT 9 (Scene 7): NASA Mission Control + Holo-Table + Pip Panicked ----------------
    elif shot_name == "s07_mission_control":
        m_floor = make_pbr("MCFloor", "#273042", roughness=0.78, noise_scale=4.0, color_var=0.08)
        m_wall = make_pbr("MCWall", "#1E273A", roughness=0.80)
        m_desk = make_pbr("MCDesk", "#3D465C", roughness=0.66)
        m_holo = make_pbr("HoloMars", "#FF6E35", roughness=0.45, emission_hex="#FF6E35", emission_strength=2.4, alpha=0.58, use_ao=False)
        m_ring = make_emissive("HoloRing", "#4ED8FF", strength=3.2)

        _box("Floor", (12, 12, 0.2), (0, 1.5, -0.1), mat=m_floor)
        _box("BackWall", (12, 0.2, 6.5), (0, 3.8, 3.0), mat=m_wall)
        # Console row & glowing telemetry screens
        _box("Console", (4.6, 0.9, 0.85), (0, 2.4, 0.42), mat=m_desk, bevel=0.02)
        _build_monitor_prop("TelA", tex["mon_telemetry"], (-1.05, 2.15, 1.28), rot_z=0.14, width=1.18, height=0.74)
        _build_monitor_prop("TelB", tex["mon_flatline"], (1.05, 2.15, 1.28), rot_z=-0.14, width=1.18, height=0.74)

        # Central hologram table
        _cyl("HoloBase", 0.72, 0.78, (0.58, -0.15, 0.39), mat=m_desk)
        _sphere("HoloPlanet", 0.34, (0.58, -0.15, 1.18), segs=24, rings=18, mat=m_holo)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.50, minor_radius=0.018, location=(0.58, -0.15, 1.18), rotation=(0.4, 0.2, 0))
        bpy.context.active_object.data.materials.append(m_ring)

        cam_s, cam_e = (-0.28, -4.45, 1.38), (-0.08, -3.72, 1.34)
        place_pip_2d_card(
            "PipS7", pip_cache, location=(-0.62, -0.35, 0.0), height=1.62,
            camera_loc=cam_s, expression="panicked", pose="hands_on_head", accessory="none",
            f_start=f_start, f_end=f_end, mouth_env=mouth_env,
        )
        setup_lighting(scene, "mission_control", hero_target=(0.0, 0.2, 1.0))
        cam, aim = create_camera(cam_s, (0.08, 0.2, 1.08), lens_mm=30.0, fstop=3.4, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, cam_s, cam_e, (0.08, 0.2, 1.08), (0.14, 0.15, 1.08))

    # ---------------- SHOT 10 (Scene 8): Tight 3D Mars Hologram — Red Plunge vs Green Orbit ----------------
    elif shot_name == "s08_plunge_holo":
        _add_starfield(45, 10, 18, seed=8)
        _build_mars("HoloMarsBig", loc=(0.0, 0.85, 0.52), radius=1.22, dark_side=False, glow_rim=True)
        m_safe = make_emissive("SafeRing", "#52FF8E", strength=4.2)
        m_bad = make_emissive("RedArrow", "#FF3D3D", strength=5.0)
        m_smoke = make_pbr("BurnSmoke", "#FF8C42", roughness=0.72, emission_hex="#FF5A22", emission_strength=2.6, use_ao=False)

        bpy.ops.mesh.primitive_torus_add(major_radius=1.82, minor_radius=0.032, location=(0.0, 0.85, 0.52), rotation=(math.radians(72), 0.12, 0))
        bpy.context.active_object.data.materials.append(m_safe)

        # Red plunging trajectory diving into Mars atmosphere
        for i in range(9):
            t = i / 8.0
            x = -1.65 + t * 1.48
            z = 1.85 - (t ** 1.65) * 1.15
            y = 0.05 + t * 0.45
            _sphere(f"PathDot_{i}", 0.068, (x, y, z), segs=12, rings=8, mat=m_bad)

        # Fiery impact smoke puff
        for i, (ox, oy, oz, r) in enumerate([
            (-0.18, 0.18, 0.72, 0.24), (-0.05, 0.24, 0.82, 0.20), (-0.30, 0.28, 0.62, 0.18),
        ]):
            _sphere(f"Burn_{i}", r, (ox, oy, oz), segs=14, rings=10, mat=m_smoke)

        setup_lighting(scene, "space_mars", hero_target=(0.0, 0.7, 0.7))
        cam, aim = create_camera((-0.65, -4.15, 1.55), (0.0, 0.85, 0.92), lens_mm=32.0, fstop=3.4, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.65, -4.15, 1.55), (-0.25, -3.25, 1.18), (0.0, 0.85, 0.92), (-0.12, 0.65, 0.75))

    # ---------------- SHOT 11 (Scene 9): Tight Medium Push-in on Pip Confused + Blurred Chalkboard ----------------
    elif shot_name == "s09_pip_confused":
        m_floor = make_pbr("M9Floor", "#232B3D", roughness=0.78)
        m_wall = make_pbr("M9Wall", "#1C2436", roughness=0.82)
        m_cb = make_image_matte_mat("ChalkMat", tex["chalkboard"], roughness=0.78)
        _box("Floor", (10, 10, 0.2), (0, 1.0, -0.1), mat=m_floor)
        _box("Wall", (10, 0.2, 6.0), (0, 2.8, 2.8), mat=m_wall)
        _uv_plane("Chalkboard", 2.65, 1.58, (-0.25, 2.65, 1.85), mat=m_cb)
        _build_monitor_prop("BgEq", tex["mon_telemetry"], (1.35, 2.25, 1.38), rot_z=-0.22, width=1.1, height=0.72)

        cam_s, cam_e = (0.0, -3.25, 1.24), (0.0, -2.55, 1.28)
        place_pip_2d_card(
            "PipS9", pip_cache, location=(0.0, 0.0, 0.0), height=1.68,
            camera_loc=cam_s, expression="confused", pose="eyebrow_raised", accessory="none",
            f_start=f_start, f_end=f_end, mouth_env=mouth_env,
        )
        setup_lighting(scene, "mission_control", hero_target=(0.0, 0.0, 1.15))
        cam, aim = create_camera(cam_s, (0.0, 0.0, 1.15), lens_mm=38.0, fstop=2.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, cam_s, cam_e, (0.0, 0.0, 1.15), (0.0, 0.0, 1.20))

    # ---------------- SHOT 12 (Scene 10): DEEP NIGHT-BLUE SPOTLIGHT — Two Rulers Side by Side ----------------
    elif shot_name == "s10_night_rulers":
        m_floor = make_pbr("NFloor", "#121C33", roughness=0.80)
        m_wall = make_pbr("NWall", "#0D162B", roughness=0.84)
        _box("Floor", (10, 10, 0.2), (0, 1.0, -0.1), mat=m_floor)
        _box("Wall", (10, 0.2, 6.0), (0, 3.0, 2.8), mat=m_wall)
        _build_desk_base("DetDesk", "#5C3D26", "#3B2616", y=0.1)

        m_inch_top = make_image_matte_mat("InchTop", tex["ruler_inch"], roughness=0.62)
        m_inch_side = make_pbr("InchSide", "#CFA138", roughness=0.65)
        m_cm_top = make_image_matte_mat("MetricTop", tex["ruler_metric"], roughness=0.48, metallic=0.35)
        m_cm_side = make_pbr("MetricSide", "#5A8EB8", roughness=0.48, metallic=0.45)

        # Two crisp 3D rulers side by side casting silky soft shadows onto dark matte wood
        _box("RulerInchBase", (2.15, 0.36, 0.048), (0.0, -0.22, 1.024), rot=(0, 0, 0.04), mat=m_inch_side, bevel=0.008)
        _uv_plane("RulerInchFace", 2.13, 0.34, (0.0, -0.22, 1.050), rot=(math.radians(-90), 0, 0.04), mat=m_inch_top)

        _box("RulerMetricBase", (2.15, 0.36, 0.048), (0.0, 0.28, 1.024), rot=(0, 0, -0.05), mat=m_cm_side, bevel=0.008)
        _uv_plane("RulerMetricFace", 2.13, 0.34, (0.0, 0.28, 1.050), rot=(math.radians(-90), 0, -0.05), mat=m_cm_top)

        setup_lighting(scene, "night_blue", hero_target=(0.0, 0.05, 1.05))
        cam, aim = create_camera((-0.42, -2.65, 2.75), (0.0, 0.05, 1.04), lens_mm=30.0, fstop=3.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.42, -2.65, 2.75), (0.38, -2.35, 2.62), (0.0, 0.05, 1.04), (0.0, 0.05, 1.04), orbit_deg=15.0)

    # ---------------- SHOT 13 (Scene 11): Engineering Desk A — Thruster Prop & Glowing Red "LB" Monitor ----------------
    elif shot_name == "s11_desk_pounds":
        m_wall = make_pbr("D11Wall", "#24212C", roughness=0.82)
        m_metal = make_pbr("ThrusterMat", "#7D8594", roughness=0.45, metallic=0.68, use_ao=False)
        m_brass = make_pbr("LampBrass", "#D69E42", roughness=0.52, metallic=0.58, use_ao=False)
        m_bulb = make_emissive("WarmBulb", "#FFD278", strength=4.6)

        _box("Wall", (10, 0.2, 6.0), (0, 2.2, 2.8), mat=m_wall)
        _build_desk_base("DeskA", "#68442B", "#422A19", y=0.2)
        _build_monitor_prop("MonLB", tex["mon_lb"], (0.34, 0.45, 1.48), rot_z=-0.16, width=1.28, height=0.84)
        # 3D metallic rocket thruster prop framed clearly on left of monitor
        _cyl("ThrStand", 0.22, 0.14, (-0.54, -0.06, 1.07), mat=m_metal)
        _cone("ThrNozzle", 0.24, 0.10, 0.56, (-0.54, -0.06, 1.38), mat=m_metal)
        # Warm desk lamp
        _cyl("LampStem", 0.03, 0.62, (-1.08, 0.38, 1.31), mat=m_brass)
        _cone("LampShade", 0.22, 0.08, 0.18, (-1.02, 0.32, 1.62), mat=m_brass)
        _sphere("LampBulb", 0.07, (-1.02, 0.32, 1.54), segs=12, rings=10, mat=m_bulb)

        setup_lighting(scene, "desk_warm", hero_target=(0.0, 0.2, 1.35))
        cam, aim = create_camera((-0.38, -3.72, 1.72), (-0.05, 0.22, 1.38), lens_mm=32.0, fstop=3.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.38, -3.72, 1.72), (-0.08, -3.22, 1.62), (-0.05, 0.22, 1.38), (0.06, 0.28, 1.40))

    # ---------------- SHOT 14 (Scene 12): Whip-Pan to Mission Desk B — Cyan "N" Monitor + Pip Deadpan With Rulers ----------------
    elif shot_name == "s12_desk_newtons":
        m_wall = make_pbr("D12Wall", "#15253E", roughness=0.82)
        m_floor = make_pbr("D12Floor", "#1A2942", roughness=0.80)
        m_globe = make_pbr("GlobeBlue", "#3E8ED8", roughness=0.58, noise_scale=2.5, color_var=0.22)
        m_ring = make_emissive("GlobeRing", "#5CEBFF", strength=3.0)

        _box("Floor", (10, 10, 0.2), (0, 1.0, -0.1), mat=m_floor)
        _box("Wall", (10, 0.2, 6.0), (0, 2.4, 2.8), mat=m_wall)
        _build_desk_base("DeskB", "#46556B", "#2D3849", y=0.35)
        _build_monitor_prop("MonN", tex["mon_n"], (-0.42, 0.52, 1.48), rot_z=0.14, width=1.18, height=0.78)
        # Orbital map globe
        _sphere("Globe", 0.24, (0.58, 0.35, 1.32), segs=22, rings=16, mat=m_globe)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.015, location=(0.58, 0.35, 1.32), rotation=(0.6, 0.25, 0))
        bpy.context.active_object.data.materials.append(m_ring)

        cam_s, cam_e = (1.35, -4.05, 1.56), (0.05, -3.72, 1.50)
        place_pip_2d_card(
            "PipS12", pip_cache, location=(0.48, -0.62, 0.0), height=1.55,
            camera_loc=cam_e, expression="deadpan", pose="hold_rulers", accessory="none",
            f_start=f_start, f_end=f_end, mouth_env=mouth_env,
        )
        setup_lighting(scene, "desk_cool", hero_target=(0.15, 0.0, 1.25))
        cam, aim = create_camera(cam_s, (0.42, 0.15, 1.28), lens_mm=30.0, fstop=3.4, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, cam_s, cam_e, (0.42, 0.15, 1.28), (0.06, 0.18, 1.26), ease="whip_in")

    # ---------------- SHOT 15 (Scene 13A): Close-up Thruster Firing Oversized Fiery Blast ----------------
    elif shot_name == "s13a_thruster_overfire":
        _add_starfield(60, 10, 20, seed=13)
        craft = _build_spacecraft("OrbiterBlast", loc=(-0.10, 0.4, 0.85), rot=(0.22, -0.18, -0.65), scale=0.88)
        m_flame = make_emissive("OverFlame", "#FF621A", strength=7.2)
        m_core = make_emissive("OverCore", "#FFE872", strength=9.0)
        blast = _cone("BlastOuter", 0.52, 0.08, 2.25, (0, 1.48, -0.26), rot=(math.radians(-90), 0, 0), mat=m_flame, parent=craft["root"])
        _cone("BlastCore", 0.28, 0.05, 1.45, (0, 1.15, -0.26), rot=(math.radians(-90), 0, 0), mat=m_core, parent=craft["root"])
        blast.keyframe_insert("scale", frame=f_start)
        blast.scale = (1.35, 1.35, 1.45)
        blast.keyframe_insert("scale", frame=f_end)

        craft["root"].keyframe_insert("location", frame=f_start)
        craft["root"].location = (-0.68, 0.22, 1.15)
        craft["root"].keyframe_insert("location", frame=f_end)

        setup_lighting(scene, "space_mars", hero_target=(0.0, 0.4, 0.90))
        cam, aim = create_camera((-0.95, -4.35, 1.20), (0.05, 0.45, 0.95), lens_mm=30.0, fstop=3.4, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.95, -4.35, 1.20), (-0.55, -3.95, 1.12), (0.05, 0.45, 0.95), (-0.28, 0.4, 1.05), shake_at_frame=f_start + 4, shake_amp=0.06)

    # ---------------- SHOT 16 (Scene 13B): Rapid Zoom Into Mars Fiery Glow (Seamless Loop -> Scene 1!) ----------------
    else:
        _add_starfield(65, 11, 22, seed=1)
        _build_mars("MarsLoop", loc=(0.65, 4.6, -0.15), radius=3.05, dark_side=False, glow_rim=True)
        _build_spacecraft("OrbiterLoop", loc=(0.15, 1.2, 0.85), rot=(0.4, -0.5, -0.6), scale=0.68, fiery_tail=True)
        setup_lighting(scene, "space_mars", hero_target=(0.4, 2.2, 0.4))
        cam, aim = create_camera((-0.25, -4.6, 0.95), (0.45, 3.6, 0.25), lens_mm=28.0, fstop=4.2, dof=False)
        animate_camera_move(cam, aim, f_start, f_end, (-0.25, -4.6, 0.95), (0.42, 0.45, 0.12), (0.45, 3.6, 0.25), (0.58, 4.2, 0.05), ease="accel_zoom")
