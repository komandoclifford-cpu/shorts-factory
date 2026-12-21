"""
Procedural 3D Hero Props & Cinematic Sets for EP002 (and reusable across future episodes).
ZERO floating PowerPoint banners — every fact is told through true 3D objects,
architecture, extruded 3D typography, and expressive character staging.
"""

import math
import random
import bpy
from .materials import make_pbr, make_wood_mat, make_emissive, make_glass
from .pip_3d import _link, _make_sphere, _make_capsule, _make_limb_segment, _make_torus


def _make_box(name: str, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel: float = 0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def _make_cyl(name: str, radius: float, depth: float, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, verts: int = 24, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def _make_3d_text(name: str, text: str, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), size: float = 0.5, extrude: float = 0.06, mat=None, align_x: str = "CENTER", parent=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.body = text
    obj.data.size = size
    obj.data.extrude = extrude
    obj.data.bevel_depth = extrude * 0.14
    obj.data.bevel_resolution = 2
    obj.data.align_x = align_x
    obj.data.align_y = "CENTER"
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def build_floor(name: str, size: float = 28.0, color_a: str = "#4D5566", color_b: str = "#383E4E", roughness: float = 0.65, wood: bool = False):
    if wood:
        mat = make_wood_mat(f"{name}_Wood", color_a, color_b, roughness=roughness)
    else:
        mat = make_pbr(f"{name}_Mat", color_a, roughness=roughness, noise_scale=6.5, noise_bump=0.14, color_var=0.22)
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.name = name
    fl.data.materials.append(mat)
    return fl


def build_french_street_set():
    """Shot 1: Sunlit French Haussmann limestone facade, cobblestone street, shutters & wrought-iron balcony."""
    root = bpy.data.objects.new("Set_FrenchStreet", None)
    _link(root)

    m_cobble = make_pbr("Cobble", "#7A746E", roughness=0.72, noise_scale=12.0, noise_bump=0.28, color_var=0.25)
    m_limestone = make_pbr("HaussmannStone", "#EBDAC0", roughness=0.68, noise_scale=5.5, noise_bump=0.09, color_var=0.12)
    m_trim = make_pbr("HaussmannTrim", "#F5ECE0", roughness=0.58)
    m_shutter = make_pbr("FrenchShutter", "#4D718C", roughness=0.52)
    m_glass = make_glass("WinGlass", "#2B3C52", alpha=0.88, roughness=0.10)
    m_iron = make_pbr("WroughtIron", "#1B1E24", roughness=0.35, metallic=0.82)
    m_warm_win = make_emissive("WarmWin", "#FFD480", strength=1.8)
    m_roof = make_pbr("ZincRoof", "#4C5869", roughness=0.45, metallic=0.4)
    m_lamp_glow = make_emissive("LampGlow", "#FFE299", strength=5.0)
    m_leaf = make_pbr("BalconyLeaf", "#4A7A4E", roughness=0.62)
    m_flower = make_pbr("BalconyFlower", "#E6526A", roughness=0.5)

    # Cobblestone street & curb
    build_floor("Street_Ground", size=34.0, color_a="#7A7269", color_b="#57504A", roughness=0.74)
    _make_box("Sidewalk", (18.0, 3.0, 0.16), loc=(0.0, 2.2, 0.08), mat=m_limestone, bevel=0.03, parent=root)

    # Haussmann apartment facade
    _make_box("FacadeMain", (12.0, 1.8, 9.2), loc=(0.0, 4.4, 4.6), mat=m_limestone, bevel=0.04, parent=root)
    # Stone ledges / cornices
    for z in (2.55, 5.45, 8.35):
        _make_box(f"Cornice_{z}", (12.4, 2.05, 0.22), loc=(0.0, 4.35, z), mat=m_trim, bevel=0.03, parent=root)
    # Mansard roof slope
    _make_box("MansardRoof", (12.2, 2.4, 1.9), loc=(0.0, 4.6, 9.4), rot=(0.24, 0, 0), mat=m_roof, parent=root)

    # Ground-floor arched doorway
    _make_box("DoorFrame", (1.6, 0.22, 2.35), loc=(0.0, 3.48, 1.25), mat=m_trim, bevel=0.04, parent=root)
    _make_box("DoorPanel", (1.28, 0.18, 2.15), loc=(0.0, 3.45, 1.18), mat=make_wood_mat("FrenchDoor", "#5C3A24", "#3B2416", 0.35), parent=root)

    # Upper shuttered windows (balcony row at z=3.75, upper row at z=6.6)
    for z_win in (3.75, 6.65):
        for x_win in (-3.2, 0.0, 3.2):
            win_mat = m_warm_win if (z_win < 5 and x_win == 0.0) else m_glass
            _make_box(f"Win_{x_win}_{z_win}", (1.22, 0.12, 1.75), loc=(x_win, 3.48, z_win), mat=win_mat, parent=root)
            _make_box(f"WinFrame_{x_win}_{z_win}", (1.42, 0.18, 0.14), loc=(x_win, 3.44, z_win + 0.92), mat=m_trim, parent=root)
            # Shutters
            for sx in (-1, 1):
                _make_box(f"Shutter_{x_win}_{z_win}_{sx}", (0.46, 0.08, 1.72), loc=(x_win + sx * 0.88, 3.43, z_win), mat=m_shutter, bevel=0.015, parent=root)

    # Hero 2nd-floor wrought-iron balcony (Jeanne stands here at z=2.76)
    _make_box("BalconySlab", (2.8, 1.15, 0.16), loc=(0.0, 2.95, 2.68), mat=m_trim, bevel=0.025, parent=root)
    # Railing bars
    _make_box("RailTop", (2.84, 0.06, 0.06), loc=(0.0, 2.42, 3.46), mat=m_iron, parent=root)
    _make_box("RailBot", (2.84, 0.05, 0.05), loc=(0.0, 2.42, 2.86), mat=m_iron, parent=root)
    for i in range(15):
        rx = -1.35 + i * 0.193
        _make_cyl(f"RailBar_{i}", 0.018, 0.72, loc=(rx, 2.42, 3.12), mat=m_iron, verts=10, parent=root)
    for sx in (-1.38, 1.38):
        _make_box(f"RailSideTop_{sx}", (0.06, 1.05, 0.06), loc=(sx, 2.92, 3.46), mat=m_iron, parent=root)
        for j in range(5):
            _make_cyl(f"RailSideBar_{sx}_{j}", 0.018, 0.72, loc=(sx, 2.52 + j * 0.21, 3.12), mat=m_iron, verts=10, parent=root)

    # Cute terracotta flower box on balcony rail
    _make_box("FlowerBox", (1.2, 0.26, 0.22), loc=(-0.72, 2.40, 2.88), mat=make_pbr("Terracotta", "#B85C3E", roughness=0.7), parent=root)
    for k in range(6):
        fx = -1.16 + k * 0.18
        _make_sphere(f"Leaf_{k}", 0.11, loc=(fx, 2.38, 3.06), mat=m_leaf, parent=root)
        _make_sphere(f"Flw_{k}", 0.055, loc=(fx + 0.02, 2.32, 3.14), mat=m_flower, parent=root)

    # Streetlamp (left mid-ground for leading line & warm glow)
    _make_cyl("LampPost", 0.065, 3.4, loc=(-2.3, 1.8, 1.7), mat=m_iron, parent=root)
    _make_sphere("LampGlobe", 0.20, loc=(-2.3, 1.8, 3.55), mat=m_lamp_glow, parent=root)

    # Side building framing far right edge (kept clear of key sunlight!)
    _make_box("SideBuildingR", (2.6, 8.0, 10.0), loc=(7.6, 3.2, 5.0), mat=make_pbr("SideStone", "#D6C2A3", roughness=0.72), parent=root)
    return root


def build_deed_and_key_prop(parent=None, loc=(0.0, -0.5, 1.05)):
    """Glowing golden house deed parchment + ornate brass key held by Pip in Shot 1."""
    grp = bpy.data.objects.new("Hero_DeedAndKey", None)
    grp.location = loc
    if parent:
        grp.parent = parent
    _link(grp)

    m_paper = make_pbr("DeedGlow", "#FFF2C9", roughness=0.52, emission_hex="#FFD980", emission_strength=0.95)
    m_seal = make_pbr("WaxSeal", "#C4272F", roughness=0.35, coat=0.45)
    m_ink = make_pbr("DeedInk", "#2B221A", roughness=0.6)
    m_brass = make_pbr("OrnateBrass", "#E8B838", roughness=0.20, metallic=0.95, emission_hex="#FFD452", emission_strength=0.55)

    # Deed sheet (tilted toward camera, held at chest level clear of Pip mouth!)
    _make_box("DeedSheet", (0.30, 0.02, 0.36), loc=(-0.22, -0.02, -0.02), rot=(0.15, 0.0, -0.18), mat=m_paper, bevel=0.005, parent=grp)
    # Ink lines on deed
    for i in range(4):
        _make_box(f"DeedLine_{i}", (0.20, 0.01, 0.016), loc=(-0.22, -0.036, 0.08 - i * 0.05), rot=(0.15, 0.0, -0.18), mat=m_ink, parent=grp)
    # Red wax seal
    _make_cyl("DeedSeal", 0.042, 0.022, loc=(-0.16, -0.038, -0.12), rot=(math.pi / 2 + 0.15, 0, -0.18), mat=m_seal, parent=grp)

    # Ornate glowing brass key
    k_grp = bpy.data.objects.new("BrassKey", None)
    k_grp.location = (0.24, -0.04, 0.06)
    k_grp.rotation_euler = (0.12, 0.42, 0.18)
    k_grp.parent = grp
    _link(k_grp)
    _make_torus("KeyBow", 0.085, 0.020, loc=(0, 0, 0.16), rot=(math.pi / 2, 0, 0), mat=m_brass, parent=k_grp)
    _make_cyl("KeyShaft", 0.020, 0.30, loc=(0, 0, -0.04), mat=m_brass, parent=k_grp)
    _make_box("KeyTooth1", (0.075, 0.024, 0.032), loc=(0.045, 0, -0.13), mat=m_brass, parent=k_grp)
    _make_box("KeyTooth2", (0.055, 0.024, 0.032), loc=(0.035, 0, -0.18), mat=m_brass, parent=k_grp)
    return grp


def build_law_office_set():
    """Shot 2: Warm wood-paneled French law office with thick parchment contract, fountain pen, brass justice scales & dust motes."""
    root = bpy.data.objects.new("Set_LawOffice", None)
    _link(root)

    m_wall = make_wood_mat("OfficePanel", "#5A3822", "#3A2214", roughness=0.45)
    m_desk = make_wood_mat("OfficeDesk", "#6E3B20", "#42210E", roughness=0.28)
    m_rug = make_pbr("OfficeRug", "#6E232C", roughness=0.85, sheen=0.4)
    m_brass = make_pbr("ScaleBrass", "#E5B946", roughness=0.20, metallic=0.95)
    m_paper = make_pbr("ContractPaper", "#F7EBD0", roughness=0.62, emission_hex="#FFE8B0", emission_strength=0.25)
    m_ink = make_pbr("PenBody", "#181C24", roughness=0.18, coat=0.8)
    m_book_cols = ["#6E232C", "#244738", "#2B3C63", "#705327"]
    m_mote = make_emissive("DustMote", "#FFE8A8", strength=2.6)

    build_floor("Office_Floor", size=20.0, color_a="#543620", color_b="#3B2314", roughness=0.42, wood=True)
    _make_box("OfficeRug", (4.8, 3.6, 0.02), loc=(0, 0.0, 0.01), mat=m_rug, parent=root)

    # Wood-paneled walls + bookshelves
    _make_box("BackWall", (14.0, 0.3, 6.5), loc=(0, 3.6, 3.25), mat=m_wall, parent=root)
    _make_box("LeftWall", (0.3, 10.0, 6.5), loc=(-4.5, 0.2, 3.25), mat=m_wall, parent=root)
    _make_box("RightWall", (0.3, 10.0, 6.5), loc=(4.5, 0.2, 3.25), mat=m_wall, parent=root)

    # Bookshelf behind desk
    _make_box("ShelfBack", (4.4, 0.42, 3.6), loc=(0, 3.25, 1.8), mat=m_desk, parent=root)
    rng = random.Random(42)
    for row in range(4):
        sz = 0.65 + row * 0.72
        _make_box(f"Shelf_{row}", (4.2, 0.45, 0.06), loc=(0, 3.22, sz), mat=m_desk, parent=root)
        x = -1.85
        while x < 1.82:
            bw = rng.uniform(0.08, 0.14)
            bh = rng.uniform(0.42, 0.56)
            bm = make_pbr(f"BookMat_{row}_{x:.1f}", rng.choice(m_book_cols), roughness=0.58)
            _make_box(f"Book_{row}_{x:.2f}", (bw, 0.30, bh), loc=(x, 3.16, sz + 0.03 + bh * 0.5), mat=bm, bevel=0.006, parent=root)
            x += bw + 0.02

    # Heavy mahogany desk (top surface z=0.78)
    _make_box("DeskTop", (2.8, 1.35, 0.10), loc=(0, -0.55, 0.74), mat=m_desk, bevel=0.02, parent=root)
    _make_box("DeskBaseL", (0.48, 1.15, 0.72), loc=(-1.05, -0.55, 0.36), mat=m_desk, parent=root)
    _make_box("DeskBaseR", (0.48, 1.15, 0.72), loc=(1.05, -0.55, 0.36), mat=m_desk, parent=root)

    # Thick parchment contract on desk
    _make_box("ContractStack", (0.56, 0.72, 0.035), loc=(0.0, -0.62, 0.805), rot=(0, 0, 0.08), mat=m_paper, bevel=0.006, parent=root)
    _make_cyl("ContractSeal", 0.055, 0.018, loc=(0.16, -0.82, 0.83), mat=make_pbr("RedWax2", "#C4262E", roughness=0.35), parent=root)

    # Fountain pen
    _make_cyl("FountainPen", 0.018, 0.32, loc=(0.24, -0.52, 0.90), rot=(0.85, 0.25, 0.6), mat=m_ink, parent=root)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.02, radius2=0.002, depth=0.06, location=(0.15, -0.62, 0.84), rotation=(0.85, 0.25, 0.6))
    nib = bpy.context.active_object
    nib.data.materials.append(m_brass)
    nib.parent = root

    # Brass Justice Scales on desk left
    sx, sy = -0.78, -0.58
    _make_cyl("ScaleBase", 0.16, 0.05, loc=(sx, sy, 0.81), mat=m_brass, parent=root)
    _make_cyl("ScalePole", 0.022, 0.64, loc=(sx, sy, 1.14), mat=m_brass, parent=root)
    _make_box("ScaleBeam", (0.64, 0.025, 0.025), loc=(sx, sy, 1.44), rot=(0, 0.09, 0), mat=m_brass, parent=root)
    for dx, dz in ((-0.28, -0.025), (0.28, 0.025)):
        _make_cyl(f"ScalePan_{dx}", 0.12, 0.025, loc=(sx + dx, sy, 1.12 + dz), mat=m_brass, parent=root)
        _make_limb_segment(f"ScaleChain_{dx}", (sx + dx, sy, 1.44 + dz), (sx + dx, sy, 1.14 + dz), radius=0.006, mat=m_brass, parent=root)

    # Floating warm sunbeam dust motes
    for i in range(18):
        mx = rng.uniform(-1.6, 1.6)
        my = rng.uniform(-1.2, 1.2)
        mz = rng.uniform(1.0, 2.8)
        _make_sphere(f"Mote_{i}", rng.uniform(0.014, 0.026), loc=(mx, my, mz), mat=m_mote, seg=8, ring=6, parent=root)
    return root


def build_money_and_mini_apt_set():
    """Shot 3: Neat stacks of green franc banknotes beside a glowing miniature 3D French apartment on velvet display stand."""
    root = bpy.data.objects.new("Set_MoneyAndMiniApt", None)
    _link(root)

    m_table = make_wood_mat("DisplayTable", "#4D2C1A", "#2C180E", roughness=0.28)
    m_velvet = make_pbr("RoyalVelvet", "#6E182B", roughness=0.88, sheen=0.75)
    m_gold = make_pbr("TrimGold", "#E6B945", roughness=0.20, metallic=0.95)
    m_bill = make_pbr("FrancGreen", "#4E9E5E", roughness=0.58, noise_scale=24.0, color_var=0.14)
    m_band = make_pbr("BillBand", "#F5E5BA", roughness=0.5)
    m_apt = make_pbr("MiniAptWall", "#F5E4C8", roughness=0.55, emission_hex="#FFE7B3", emission_strength=0.38)
    m_apt_win = make_emissive("MiniAptWin", "#FFD466", strength=3.6)
    m_roof = make_pbr("MiniRoof", "#3F4E66", roughness=0.45)

    build_floor("S3_Floor", size=24.0, color_a="#3D2618", color_b="#29170D", roughness=0.45, wood=True)
    # Dark paneled back wall so glowing apartment pops!
    _make_box("S3_BackWall", (16.0, 0.4, 7.0), loc=(0, 3.8, 3.5), mat=make_pbr("S3_Wall", "#2B3242", roughness=0.72), parent=root)

    # Display table (top z=0.85)
    _make_box("S3_Table", (3.6, 1.8, 0.12), loc=(0, -0.45, 0.79), mat=m_table, bevel=0.025, parent=root)
    for lx in (-1.45, 1.45):
        for ly in (-1.1, 0.2):
            _make_cyl(f"S3_Leg_{lx}_{ly}", 0.06, 0.76, loc=(lx, ly, 0.38), mat=m_table, parent=root)

    # Neat stacks of green franc banknotes (foreground LEFT)
    stack_coords = [(-0.78, -0.78, 0.16), (-0.52, -0.72, 0.22), (-0.72, -0.48, 0.28), (-0.42, -0.44, 0.14)]
    for i, (bx, by, bh) in enumerate(stack_coords):
        _make_box(f"BillStack_{i}", (0.24, 0.12, bh), loc=(bx, by, 0.85 + bh * 0.5), rot=(0, 0, i * 0.14 - 0.15), mat=m_bill, bevel=0.008, parent=root)
        _make_box(f"BillBand_{i}", (0.05, 0.126, bh + 0.004), loc=(bx, by, 0.85 + bh * 0.5), rot=(0, 0, i * 0.14 - 0.15), mat=m_band, parent=root)

    # Velvet display pedestal (foreground RIGHT)
    px, py = 0.58, -0.58
    _make_cyl("VelvetStand", 0.54, 0.18, loc=(px, py, 0.94), mat=m_velvet, verts=32, parent=root)
    _make_torus("StandTrim", 0.54, 0.024, loc=(px, py, 1.03), mat=m_gold, parent=root)
    _make_torus("StandBaseTrim", 0.55, 0.024, loc=(px, py, 0.85), mat=m_gold, parent=root)

    # Glowing miniature 3D French apartment on the velvet stand!
    apt = bpy.data.objects.new("MiniFrenchApt", None)
    apt.location = (px, py, 1.03)
    apt.parent = root
    _link(apt)
    _make_box("MiniBody", (0.58, 0.44, 0.72), loc=(0, 0, 0.36), mat=m_apt, bevel=0.015, parent=apt)
    _make_box("MiniRoof", (0.64, 0.50, 0.18), loc=(0, 0, 0.80), mat=m_roof, bevel=0.02, parent=apt)
    _make_cyl("MiniChimney", 0.05, 0.16, loc=(0.18, 0.08, 0.94), mat=m_apt, parent=apt)
    # Glowing tiny windows + balconies
    for row in (0.20, 0.44, 0.62):
        for col in (-0.17, 0.0, 0.17):
            _make_box(f"MiniWin_{row}_{col}", (0.09, 0.02, 0.12), loc=(col, -0.222, row), mat=m_apt_win, parent=apt)
        _make_box(f"MiniLedge_{row}", (0.61, 0.05, 0.02), loc=(0, -0.24, row - 0.065), mat=m_gold, parent=apt)
    return root


def build_towering_cake_set():
    """Shot 4: Ridiculous towering multi-tier 3D birthday cake with glowing candles & 3D extruded numbers 95, 100, 110."""
    root = bpy.data.objects.new("Set_ToweringCake", None)
    _link(root)

    m_frost_a = make_pbr("FrostCream", "#FFF2DA", roughness=0.42, sheen=0.2)
    m_frost_b = make_pbr("FrostPink", "#F28BA8", roughness=0.44, sheen=0.2)
    m_frost_c = make_pbr("FrostMint", "#7BD4B8", roughness=0.44, sheen=0.2)
    m_frost_d = make_pbr("FrostGold", "#FFD166", roughness=0.35, metallic=0.2)
    m_candle = make_pbr("CandleWax", "#FF6B6B", roughness=0.4)
    m_flame = make_emissive("CandleFlame", "#FFD14D", strength=6.5)
    m_num = make_pbr("AgeNumGold", "#FFD84D", roughness=0.22, metallic=0.85, emission_hex="#FFBA26", emission_strength=0.65)
    m_plate = make_pbr("CakePlate", "#F0F2F7", roughness=0.18, specular=0.85, coat=0.65)

    build_floor("S4_Floor", size=26.0, color_a="#3A425E", color_b="#262C42", roughness=0.62)
    _make_box("S4_BackWall", (18.0, 0.4, 12.0), loc=(0, 4.5, 6.0), mat=make_pbr("S4_Wall", "#2B344D", roughness=0.72), parent=root)

    # Platter
    _make_cyl("CakeStand", 1.35, 0.14, loc=(0.38, 0.2, 0.07), mat=m_plate, verts=36, parent=root)

    # 7 absurdly tall stacked tiers!
    tiers = [
        (1.05, 0.62, m_frost_a),
        (0.90, 0.60, m_frost_b),
        (0.78, 0.58, m_frost_a),
        (0.68, 0.56, m_frost_c),
        (0.58, 0.54, m_frost_b),
        (0.49, 0.52, m_frost_d),
        (0.40, 0.50, m_frost_a),
    ]
    z = 0.14
    cx, cy = 0.38, 0.2
    for idx, (r, h, mat) in enumerate(tiers):
        _make_cyl(f"CakeTier_{idx}", r, h, loc=(cx, cy, z + h * 0.5), mat=mat, verts=32, parent=root)
        # Decorative frosting ring
        _make_torus(f"FrostRing_{idx}", r, 0.055, loc=(cx, cy, z + h), mat=m_frost_a if mat != m_frost_a else m_frost_b, parent=root)
        # Ring of glowing candles around each ledge
        if idx in (1, 3, 5, 6):
            n_can = 6 if idx < 6 else 5
            cr = r * 0.72
            for k in range(n_can):
                ang = k * (2 * math.pi / n_can) + idx * 0.4
                kx = cx + math.cos(ang) * cr
                ky = cy + math.sin(ang) * cr
                _make_cyl(f"Candle_{idx}_{k}", 0.028, 0.24, loc=(kx, ky, z + h + 0.12), mat=m_candle, verts=12, parent=root)
                _make_sphere(f"Flame_{idx}_{k}", 0.042, scale=(0.65, 0.65, 1.45), loc=(kx, ky, z + h + 0.28), mat=m_flame, seg=10, ring=8, parent=root)
        z += h

    # Crisp 3D extruded floating numbers (diegetic props — clear of Pip head!)
    _make_3d_text("Num_95", "95", loc=(-0.82, -0.35, 1.88), size=0.56, extrude=0.08, mat=m_num, parent=root)
    _make_3d_text("Num_100", "100", loc=(-0.84, -0.35, 2.98), size=0.60, extrude=0.08, mat=m_num, parent=root)
    _make_3d_text("Num_110", "110", loc=(-0.78, -0.35, 4.10), size=0.66, extrude=0.09, mat=make_emissive("Num110Glow", "#FF6B4A", strength=1.8), parent=root)
    return root


def build_sunset_cafe_set():
    """Shot 5: Warm sunset French bistro cafe table (espresso + chocolate bar) + avalanche of mailed checks burying Pip."""
    root = bpy.data.objects.new("Set_SunsetCafe", None)
    _link(root)

    m_cobble = make_pbr("CafeCobble", "#826A5C", roughness=0.72, noise_scale=11.0, noise_bump=0.22, color_var=0.2)
    m_marble = make_pbr("BistroMarble", "#F2ECE1", roughness=0.22, coat=0.6)
    m_iron = make_pbr("BistroIron", "#1E222A", roughness=0.35, metallic=0.8)
    m_cup = make_pbr("EspressoCup", "#FFFDF8", roughness=0.16, coat=0.7)
    m_coffee = make_pbr("EspressoLiquid", "#2B180E", roughness=0.12)
    m_choc = make_pbr("ChocBar", "#542C1A", roughness=0.28, coat=0.35)
    m_foil = make_pbr("ChocFoil", "#E0B348", roughness=0.22, metallic=0.92)
    m_env = make_pbr("MailEnvelope", "#FFF9EC", roughness=0.52)
    m_env_edge = make_pbr("MailEdge", "#EADBC2", roughness=0.58)
    m_check = make_pbr("CheckGreen", "#BCE6CB", roughness=0.52)
    m_awning = make_pbr("CafeAwning", "#9E2B38", roughness=0.68, sheen=0.3)
    m_wall = make_pbr("CafeFacade", "#E0B896", roughness=0.68)

    build_floor("S5_Ground", size=30.0, color_a="#806556", color_b="#59453B", roughness=0.72)
    _make_box("CafeBackWall", (16.0, 0.6, 7.0), loc=(0, 3.8, 3.5), mat=m_wall, parent=root)
    _make_box("CafeAwning", (12.0, 2.2, 0.2), loc=(0, 2.6, 3.1), rot=(0.28, 0, 0), mat=m_awning, parent=root)

    # Bistro table on LEFT for Jeanne (x=-1.15)
    tx, ty = -1.15, -0.35
    _make_cyl("BistroTop", 0.56, 0.06, loc=(tx, ty, 0.78), mat=m_marble, verts=32, parent=root)
    _make_cyl("BistroPole", 0.045, 0.74, loc=(tx, ty, 0.39), mat=m_iron, parent=root)
    _make_cyl("BistroBase", 0.34, 0.04, loc=(tx, ty, 0.02), mat=m_iron, parent=root)
    # Espresso cup & saucer
    _make_cyl("Saucer", 0.11, 0.018, loc=(tx - 0.16, ty - 0.10, 0.82), mat=m_cup, parent=root)
    _make_cyl("Cup", 0.068, 0.095, loc=(tx - 0.16, ty - 0.10, 0.87), mat=m_cup, parent=root)
    _make_cyl("Coffee", 0.058, 0.02, loc=(tx - 0.16, ty - 0.10, 0.915), mat=m_coffee, parent=root)
    # Chocolate bar on table + wrapper
    _make_box("ChocBar", (0.24, 0.12, 0.032), loc=(tx + 0.14, ty - 0.12, 0.83), rot=(0, 0, 0.28), mat=m_choc, bevel=0.005, parent=root)
    _make_box("ChocWrapper", (0.12, 0.13, 0.038), loc=(tx + 0.22, ty - 0.10, 0.83), rot=(0, 0, 0.28), mat=m_foil, parent=root)

    # Overflowing avalanche of crisp mailed envelopes & green checks burying Pip on RIGHT (NO smooth grey ball!)
    rng = random.Random(99)
    px, py = 1.15, -0.25
    for i in range(110):
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(0.18, 0.98)
        layer = i / 110.0
        ez = 0.04 + (1.0 - (rad / 1.12) ** 1.3) * rng.uniform(0.25, 0.92)
        ex = px + math.cos(ang) * rad
        ey = py + math.sin(ang) * rad * 0.85
        rot = (rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.uniform(0, math.pi))
        mat = m_check if i % 3 == 0 else (m_env if i % 2 == 0 else m_env_edge)
        _make_box(f"Mail_{i}", (0.30, 0.18, 0.020), loc=(ex, ey, ez), rot=rot, mat=mat, bevel=0.003, parent=root)
    return root


def build_rising_chart_office_set():
    """Shot 6: Moody dim office with giant glowing red 3D bar graph punching through the ceiling + smoking calculator."""
    root = bpy.data.objects.new("Set_RisingChart", None)
    _link(root)

    m_wall = make_pbr("S6_Wall", "#232B3D", roughness=0.72)
    m_ceil = make_pbr("S6_Ceil", "#323C52", roughness=0.68)
    m_bar_ok = make_pbr("BarOK", "#4882C4", roughness=0.35, emission_hex="#336FB5", emission_strength=0.35)
    m_bar_red = make_emissive("BarRedGlow", "#FF3B3B", strength=2.4)
    m_calc = make_pbr("CalcBody", "#2E323C", roughness=0.32, coat=0.45)
    m_scr = make_emissive("CalcScreen", "#72F2A8", strength=1.6)
    m_smoke = make_pbr("SmokePuff", "#D8DEE8", roughness=0.9, alpha=0.55)
    m_desk = make_wood_mat("S6_Desk", "#4A3022", "#2D1C12", roughness=0.38)

    build_floor("S6_Floor", size=24.0, color_a="#252A36", color_b="#191D26", roughness=0.58)
    _make_box("S6_BackWall", (16.0, 0.4, 7.0), loc=(0, 3.8, 3.5), mat=m_wall, parent=root)
    # Ceiling panel with hole punched through on right
    _make_box("S6_CeilL", (7.0, 6.0, 0.25), loc=(-3.6, 1.0, 3.65), mat=m_ceil, parent=root)
    _make_box("S6_CeilR", (5.0, 6.0, 0.25), loc=(4.2, 1.0, 3.65), mat=m_ceil, parent=root)

    # 3D rising bar chart!
    bars = [(-0.18, 0.72, m_bar_ok), (0.30, 1.38, m_bar_ok), (0.78, 2.22, m_bar_red), (1.28, 4.95, m_bar_red)]
    for i, (bx, bh, mat) in enumerate(bars):
        _make_box(f"ChartBar_{i}", (0.38, 0.38, bh), loc=(bx, 1.55, bh * 0.5), mat=mat, bevel=0.02, parent=root)
    # Shattered ceiling debris chunks flying out around the giant red bar!
    rng = random.Random(66)
    for k in range(10):
        dx = 1.28 + rng.uniform(-0.75, 0.75)
        dy = 1.55 + rng.uniform(-0.45, 0.45)
        dz = 3.55 + rng.uniform(-0.35, 0.45)
        _make_box(f"Debris_{k}", (0.18, 0.14, 0.08), loc=(dx, dy, dz), rot=(rng.uniform(0, 2), rng.uniform(0, 2), rng.uniform(0, 2)), mat=m_ceil, parent=root)

    # Foreground desk + smoking 3D calculator shifted RIGHT of Pip so smoke never blocks Pip's face!
    _make_box("S6_Desk", (1.35, 0.72, 0.72), loc=(-0.52, -0.58, 0.36), mat=m_desk, bevel=0.02, parent=root)
    cx, cy, cz = -0.22, -0.62, 0.80
    _make_box("Calc", (0.28, 0.36, 0.06), loc=(cx, cy, cz), rot=(0.18, 0, -0.28), mat=m_calc, bevel=0.012, parent=root)
    _make_box("CalcScr", (0.22, 0.09, 0.02), loc=(cx + 0.01, cy + 0.09, cz + 0.03), rot=(0.18, 0, -0.28), mat=m_scr, parent=root)
    # Rising cartoon smoke puffs (drifting gently right-upward, completely clear of Pip!)
    for s in range(5):
        _make_sphere(
            f"Smoke_{s}",
            0.065 + s * 0.028,
            loc=(cx + 0.08 * s + 0.04 * math.sin(s * 1.4), cy + 0.02 * s, cz + 0.15 + s * 0.15),
            mat=m_smoke, seg=14, ring=10, parent=root,
        )
    return root


def build_night_trophy_set():
    """Shot 7 (DEEP NIGHT-BLUE SHIFT): Golden spotlight beam shining down on gleaming 3D gold pedestal & '122 YEARS' trophy."""
    root = bpy.data.objects.new("Set_NightTrophy", None)
    _link(root)

    m_floor = make_pbr("NightFloor", "#112040", roughness=0.28, specular=0.75, coat=0.45)
    m_ped = make_pbr("DarkPedestal", "#162447", roughness=0.35, specular=0.7)
    m_gold = make_pbr("TrophyGold", "#FFD24D", roughness=0.14, metallic=0.96, emission_hex="#FFB72B", emission_strength=0.35)
    m_plaque = make_pbr("PlaqueDark", "#0F172A", roughness=0.25, metallic=0.4)
    m_text = make_emissive("TrophyText", "#FFE066", strength=2.2)
    m_beam = make_pbr("SpotBeamCone", "#FFE594", roughness=0.9, alpha=0.042, emission_hex="#FFE280", emission_strength=0.68)

    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.data.materials.append(m_floor)
    fl.parent = root

    # Pedestal (top at z=1.18)
    _make_cyl("PedestalBase", 0.62, 0.14, loc=(0, 0, 0.07), mat=m_gold, verts=32, parent=root)
    _make_cyl("PedestalCol", 0.46, 1.02, loc=(0, 0, 0.64), mat=m_ped, verts=32, parent=root)
    _make_cyl("PedestalCap", 0.54, 0.10, loc=(0, 0, 1.18), mat=m_gold, verts=32, parent=root)

    # Plaque raised clearly above bottom caption safe zone!
    _make_box("PlaquePlate", (0.68, 0.06, 0.30), loc=(0, -0.45, 0.96), mat=m_plaque, bevel=0.015, parent=root)
    _make_3d_text("PlaqueText", "122\nYEARS", loc=(0, -0.49, 0.96), size=0.12, extrude=0.018, mat=m_text, parent=root)

    # Gleaming giant 3D World Record Trophy cup!
    cup_z = 1.23
    _make_cyl("TrophyFoot", 0.24, 0.10, loc=(0, 0, cup_z + 0.05), mat=m_gold, verts=28, parent=root)
    _make_cyl("TrophyStem", 0.06, 0.34, loc=(0, 0, cup_z + 0.25), mat=m_gold, verts=20, parent=root)
    # Flared trophy bowl
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.15, radius2=0.36, depth=0.58, location=(0, 0, cup_z + 0.70))
    bowl = bpy.context.active_object
    bowl.name = "TrophyBowl"
    bpy.ops.object.shade_smooth()
    bowl.data.materials.append(m_gold)
    bowl.parent = root
    _make_torus("TrophyRim", 0.36, 0.025, loc=(0, 0, cup_z + 0.99), mat=m_gold, parent=root)
    # Handles
    for sx in (-1, 1):
        _make_torus(f"TrophyHandle_{sx}", 0.16, 0.028, loc=(sx * 0.34, 0, cup_z + 0.74), rot=(math.pi / 2, 0, 0), mat=m_gold, parent=root)
    # Bold 3D "122" crown above the cup
    _make_3d_text("Crown122", "122", loc=(0, -0.02, cup_z + 1.28), size=0.38, extrude=0.055, mat=m_text, parent=root)

    # Silky golden spotlight cone extending all the way to the floor (ZERO hard cutoff line!)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.65, radius2=0.22, depth=6.2, location=(0, 0, 2.95))
    cone = bpy.context.active_object
    cone.name = "GoldenLightBeam"
    cone.data.materials.append(m_beam)
    if hasattr(cone, "visible_shadow"):
        cone.visible_shadow = False
    cone.parent = root
    return root


def build_night_courtroom_gavel_set():
    """Shot 8: Dramatic night-blue courtroom desk, glowing contract, and massive shiny mahogany 3D gavel slamming down."""
    root = bpy.data.objects.new("Set_NightCourtroom", None)
    _link(root)

    m_floor = make_pbr("CourtFloor", "#0E1A35", roughness=0.32, coat=0.35)
    m_desk = make_wood_mat("CourtBench", "#4D2316", "#291009", roughness=0.24)
    m_gavel = make_wood_mat("MahoganyGavel", "#78291A", "#3D120A", roughness=0.18)
    m_brass = make_pbr("GavelBrass", "#F2C44D", roughness=0.16, metallic=0.96)
    m_paper = make_pbr("GlowContract", "#FFF0C2", roughness=0.45, emission_hex="#FFD56B", emission_strength=1.15)
    m_spark = make_emissive("ImpactSpark", "#FFE066", strength=7.5)

    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.data.materials.append(m_floor)
    fl.parent = root

    # Back wall dark blue-slate pillars
    _make_box("CourtBack", (18.0, 0.4, 8.0), loc=(0, 4.2, 4.0), mat=make_pbr("CourtWall", "#0D1833", roughness=0.7), parent=root)
    for px in (-3.2, -1.6, 1.6, 3.2):
        _make_cyl(f"Pillar_{px}", 0.24, 7.2, loc=(px, 3.6, 3.6), mat=make_pbr("PillarMat", "#18294F", roughness=0.55), parent=root)

    # Judge bench / desk (top z=0.86)
    _make_box("JudgeBench", (4.2, 1.45, 0.86), loc=(0, -0.5, 0.43), mat=m_desk, bevel=0.03, parent=root)
    # Sound block on left-center foreground
    _make_cyl("SoundBlock", 0.30, 0.10, loc=(-0.45, -0.78, 0.91), mat=m_gavel, verts=32, parent=root)
    # Glowing contract beneath gavel
    _make_box("FinalContract", (0.72, 0.56, 0.025), loc=(-0.45, -0.78, 0.97), rot=(0, 0, -0.14), mat=m_paper, bevel=0.004, parent=root)

    # Massive animated 3D mahogany gavel angled across frame so full silhouette & brass bands read clearly!
    gavel_pivot = bpy.data.objects.new("GavelPivot", None)
    gavel_pivot.location = (0.34, -0.78, 1.08)
    gavel_pivot.parent = root
    _link(gavel_pivot)

    g_sub = bpy.data.objects.new("GavelBody", None)
    g_sub.rotation_euler = (0.0, 0.0, 0.72)  # angled hero profile!
    g_sub.parent = gavel_pivot
    _link(g_sub)

    _make_cyl("GavelHandle", 0.052, 1.06, loc=(-0.44, 0, 0.04), rot=(0, math.pi / 2, 0), mat=m_gavel, parent=g_sub)
    _make_cyl("GavelHead", 0.185, 0.56, loc=(-0.82, 0, 0.04), rot=(math.pi / 2, 0, 0), mat=m_gavel, verts=28, parent=g_sub)
    for dy in (-0.22, 0.22):
        _make_torus(f"GavelBand_{dy}", 0.190, 0.024, loc=(-0.82, dy, 0.04), rot=(math.pi / 2, 0, 0), mat=m_brass, parent=g_sub)

    # Spark burst group (hidden until slam impact!)
    sparks = bpy.data.objects.new("ImpactSparks", None)
    sparks.location = (-0.45, -0.78, 1.04)
    sparks.parent = root
    _link(sparks)
    spark_objs = []
    for i in range(10):
        ang = i * (2 * math.pi / 10)
        sp = _make_sphere(f"Spark_{i}", 0.042, loc=(math.cos(ang) * 0.25, math.sin(ang) * 0.25, 0.12), mat=m_spark, seg=8, ring=6, parent=sparks)
        spark_objs.append((sp, ang))

    return {"root": root, "gavel_pivot": gavel_pivot, "sparks": spark_objs}
