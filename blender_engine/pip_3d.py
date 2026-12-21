"""
TRUE 3D PIP RIG — Original Stylized 3D Mascot (ZERO 2D billboards!)
Features:
- Smooth 3D rounded capsule torso in bright mustard-yellow hoodie (#F5B82E)
  with sculpted 3D hood collar, kangaroo pocket, and drawstrings
- Smooth 3D rounded head with dark charcoal styled hair tuft
- Real 3D oversized round black-rimmed glasses catching crisp specular light
- Expressive 3D face geometry (eyes, pupils, catchlights, articulated brows,
  animated mouth synced to 30fps mouthEnvelope, optional sweat drops)
- Thin articulated 3D arms/hands/legs/sneakers with pose presets and living motion
"""

import math
import bpy
from .materials import make_pbr, make_glass


def _link(obj: bpy.types.Object, col: bpy.types.Collection | None = None):
    target = col or bpy.context.scene.collection
    if obj.name not in target.objects:
        target.objects.link(obj)
    return obj


def _make_sphere(name: str, radius: float, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, seg=24, ring=16, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=radius, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def _make_capsule(name: str, radius: float, depth: float, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, seg=20, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=radius, depth=depth, location=loc, rotation=rot)
    body = bpy.context.active_object
    body.name = name
    bpy.ops.object.shade_smooth()
    if mat:
        body.data.materials.append(mat)
    # Round caps
    for s in (-1, 1):
        cap = _make_sphere(f"{name}_cap{s}", radius, loc=(0, 0, s * depth * 0.5), mat=mat, seg=seg, ring=10, parent=body)
    if parent:
        body.parent = parent
    return body


def _make_limb_segment(name: str, p0, p1, radius: float, mat, parent=None):
    """Create a smooth 3D rounded cylinder connecting point p0 to p1 in parent space."""
    import mathutils
    v0 = mathutils.Vector(p0)
    v1 = mathutils.Vector(p1)
    diff = v1 - v0
    length = diff.length
    mid = (v0 + v1) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=radius, depth=max(0.02, length), location=mid)
    obj = bpy.context.active_object
    obj.name = name
    if length > 1e-4:
        quat = mathutils.Vector((0, 0, 1)).rotation_difference(diff.normalized())
        obj.rotation_euler = quat.to_euler()
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def _make_torus(name: str, major_r: float, minor_r: float, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=32, minor_segments=12,
        major_radius=major_r, minor_radius=minor_r,
        location=loc, rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def build_pip_3d(
    name: str = "Pip",
    location=(0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    scale: float = 1.0,
    expression: str = "neutral",
    pose: str = "standing",
    mouth_open: float = 0.0,
    sweat: bool = False,
) -> dict:
    """
    Build Pip facing -Y (so camera placed at negative Y looking +Y sees Pip's face).
    Total height at scale=1.0 is ~1.72m (feet flush on z=0).
    Returns dict of rig parts for animation (root, head, mouth, left_arm, right_arm, eyelids, sweat_drops).
    """
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)
    root.scale = (scale, scale, scale)
    _link(root)

    # Materials
    m_hoodie = make_pbr("Pip_Hoodie", "#F5B82E", roughness=0.58, sheen=0.35, noise_scale=28.0, noise_bump=0.04, color_var=0.05)
    m_hoodie_dark = make_pbr("Pip_HoodieDark", "#D4951A", roughness=0.62, sheen=0.3)
    m_cord = make_pbr("Pip_Cord", "#FFF6E0", roughness=0.55)
    m_skin = make_pbr("Pip_Skin", "#FBE0C8", roughness=0.44, sheen=0.18, specular=0.45)
    m_pants = make_pbr("Pip_Pants", "#263047", roughness=0.62, sheen=0.22)
    m_hair = make_pbr("Pip_Hair", "#232028", roughness=0.52, specular=0.38)
    m_glasses = make_pbr("Pip_Glasses", "#14141A", roughness=0.18, metallic=0.15, specular=0.85, coat=0.65)
    m_lens = make_glass("Pip_Lens", "#DCEEFF", alpha=0.16, roughness=0.05)
    m_eye_w = make_pbr("Pip_EyeWhite", "#FFFFFF", roughness=0.16, specular=0.8, coat=0.5)
    m_pupil = make_pbr("Pip_Pupil", "#121018", roughness=0.12, specular=0.95, coat=0.8)
    m_mouth = make_pbr("Pip_Mouth", "#301218", roughness=0.42)
    m_tongue = make_pbr("Pip_Tongue", "#D95F6E", roughness=0.48)
    m_limb = make_pbr("Pip_Limb", "#1C1A24", roughness=0.48, specular=0.35)
    m_shoe = make_pbr("Pip_Shoe", "#2D3652", roughness=0.42, specular=0.45)
    m_sole = make_pbr("Pip_Sole", "#F2EFEA", roughness=0.55)
    m_sweat = make_pbr("Pip_Sweat", "#63C5FF", roughness=0.08, coat=0.95, emission_hex="#63C5FF", emission_strength=0.45)

    # Pose offsets
    crouch = 0.0
    torso_tilt_x = 0.0
    torso_tilt_y = 0.0
    if pose == "buried_checks":
        crouch = -0.34
    elif pose == "signing":
        torso_tilt_x = 0.22
    elif pose == "holding_prop":
        torso_tilt_x = -0.05
    elif pose == "staring_calc":
        torso_tilt_x = 0.16
    elif pose == "panicking":
        torso_tilt_x = -0.08
    elif pose == "smirk":
        torso_tilt_y = 0.06
        torso_tilt_x = -0.04
    elif pose == "wide_eyed":
        torso_tilt_x = -0.06

    # Torso pivot
    torso_pivot = bpy.data.objects.new(f"{name}_TorsoPivot", None)
    torso_pivot.location = (0.0, 0.0, 0.56 + crouch)
    torso_pivot.rotation_euler = (torso_tilt_x, torso_tilt_y, 0.0)
    torso_pivot.parent = root
    _link(torso_pivot)

    # Smooth 3D capsule hoodie torso ending cleanly at ribbed hem
    torso = _make_capsule(
        f"{name}_HoodieTorso",
        radius=0.26, depth=0.31,
        loc=(0.0, 0.0, 0.285),
        mat=m_hoodie, seg=28, parent=torso_pivot,
    )
    torso.scale = (1.02, 0.88, 1.0)

    # Dark navy pants pelvis tucked cleanly below hoodie hem
    pelvis = _make_sphere(
        f"{name}_PantsPelvis",
        radius=0.235, scale=(1.02, 0.86, 0.62),
        loc=(0.0, 0.0, 0.05),
        mat=m_pants, seg=24, ring=12, parent=torso_pivot,
    )

    # Hoodie bottom ribbing hem
    hem = _make_torus(
        f"{name}_HoodieHem",
        major_r=0.238, minor_r=0.046,
        loc=(0.0, 0.0, 0.11),
        mat=m_hoodie_dark, parent=torso_pivot,
    )
    hem.scale = (1.02, 0.87, 0.88)

    # Kangaroo pocket on front (-Y)
    pocket = _make_sphere(
        f"{name}_Pocket",
        radius=0.142, scale=(1.16, 0.30, 0.56),
        loc=(0.0, -0.220, 0.22),
        mat=m_hoodie_dark, parent=torso_pivot,
    )

    # 3D sculpted hood collar wrapping around neck
    collar = _make_torus(
        f"{name}_HoodCollar",
        major_r=0.19, minor_r=0.068,
        loc=(0.0, 0.02, 0.49),
        rot=(0.14, 0.0, 0.0),
        mat=m_hoodie, parent=torso_pivot,
    )
    collar.scale = (1.06, 0.96, 1.0)

    # Draped hood bulge at back (+Y)
    _make_sphere(
        f"{name}_HoodBack",
        radius=0.19, scale=(1.05, 0.72, 0.66),
        loc=(0.0, 0.19, 0.47),
        mat=m_hoodie_dark, parent=torso_pivot,
    )

    # Two 3D drawstrings hanging down front
    for sx in (-0.065, 0.065):
        _make_limb_segment(
            f"{name}_Drawstring_{'L' if sx < 0 else 'R'}",
            (sx, -0.195, 0.47),
            (sx * 1.15, -0.252, 0.29),
            radius=0.013, mat=m_cord, parent=torso_pivot,
        )
        _make_sphere(
            f"{name}_Aglet_{'L' if sx < 0 else 'R'}",
            radius=0.019, loc=(sx * 1.15, -0.252, 0.285),
            mat=m_cord, seg=10, ring=8, parent=torso_pivot,
        )

    # Head pivot
    head_pivot = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head_pivot.location = (0.0, -0.01, 0.78)
    head_pivot.parent = torso_pivot
    _link(head_pivot)

    # Smooth 3D egg-rounded head
    _make_sphere(
        f"{name}_Head",
        radius=0.31, scale=(1.03, 0.94, 0.98),
        loc=(0.0, 0.0, 0.0),
        mat=m_skin, seg=32, ring=22, parent=head_pivot,
    )

    # Ears
    for sx in (-1, 1):
        _make_sphere(
            f"{name}_Ear_{sx}",
            radius=0.055, scale=(0.48, 0.68, 0.95),
            loc=(sx * 0.315, 0.02, -0.01),
            mat=m_skin, seg=14, ring=10, parent=head_pivot,
        )

    # Dark charcoal stylized 3D hair cap + sculpted front tuft swoop
    hair_cap = _make_sphere(
        f"{name}_HairCap",
        radius=0.322, scale=(1.04, 0.98, 0.74),
        loc=(0.0, 0.055, 0.125),
        rot=(-0.22, 0.0, 0.0),
        mat=m_hair, seg=28, ring=16, parent=head_pivot,
    )
    # Front stylish swoop tufts
    tufts = [
        ((-0.09, -0.20, 0.25), (0.28, -0.35, 0.2), (0.14, 0.10, 0.075)),
        ((0.05, -0.22, 0.27), (0.22, 0.25, -0.1), (0.16, 0.11, 0.085)),
        ((0.18, -0.15, 0.22), (0.12, 0.55, -0.3), (0.12, 0.09, 0.07)),
    ]
    for idx, (tl, tr, ts) in enumerate(tufts):
        t_obj = _make_sphere(f"{name}_HairTuft{idx}", radius=1.0, scale=ts, loc=tl, mat=m_hair, seg=16, ring=12, parent=head_pivot)
        t_obj.rotation_euler = tr

    # Subtle cute rounded nose
    _make_sphere(
        f"{name}_Nose",
        radius=0.036, scale=(0.95, 1.08, 0.85),
        loc=(0.0, -0.305, -0.025),
        mat=m_skin, seg=14, ring=10, parent=head_pivot,
    )

    # Real 3D OVERSIZED ROUND BLACK-RIMMED GLASSES
    glasses_y = -0.305
    eye_x = 0.122
    eye_z = 0.035
    for sx, side in ((-1, "L"), (1, "R")):
        _make_torus(
            f"{name}_GlassesRim_{side}",
            major_r=0.108, minor_r=0.017,
            loc=(sx * eye_x, glasses_y, eye_z),
            rot=(math.pi / 2.0, 0.0, sx * 0.08),
            mat=m_glasses, parent=head_pivot,
        )
        # Subtle reflective lens
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=24, radius=0.098, depth=0.006,
            location=(sx * eye_x, glasses_y + 0.006, eye_z),
            rotation=(math.pi / 2.0, 0.0, sx * 0.08),
        )
        lens = bpy.context.active_object
        lens.name = f"{name}_Lens_{side}"
        lens.data.materials.append(m_lens)
        lens.parent = head_pivot
        # Temple arm back to ear
        _make_limb_segment(
            f"{name}_Temple_{side}",
            (sx * (eye_x + 0.106), glasses_y + 0.01, eye_z),
            (sx * 0.308, 0.04, 0.01),
            radius=0.011, mat=m_glasses, parent=head_pivot,
        )
    # Bridge connecting frames
    _make_limb_segment(
        f"{name}_GlassesBridge",
        (-eye_x + 0.095, glasses_y - 0.004, eye_z + 0.01),
        (eye_x - 0.095, glasses_y - 0.004, eye_z + 0.01),
        radius=0.014, mat=m_glasses, parent=head_pivot,
    )

    # Eyes, pupils & glossy catchlights
    eye_scale_z = 1.0
    pupil_scale = 1.0
    if expression in ("shocked", "panicked", "wide_eyed"):
        eye_scale_z = 1.18
        pupil_scale = 0.72
    elif expression == "smug":
        eye_scale_z = 0.62
    elif expression == "deadpan":
        eye_scale_z = 0.52
    elif expression == "laughing":
        eye_scale_z = 0.35

    for sx, side in ((-1, "L"), (1, "R")):
        _make_sphere(
            f"{name}_Eye_{side}",
            radius=0.072, scale=(0.95, 0.42, eye_scale_z),
            loc=(sx * eye_x, -0.268, eye_z),
            mat=m_eye_w, seg=18, ring=12, parent=head_pivot,
        )
        _make_sphere(
            f"{name}_Pupil_{side}",
            radius=0.036 * pupil_scale, scale=(1.0, 0.45, 1.0),
            loc=(sx * eye_x, -0.295, eye_z - (0.004 if expression == "smug" else 0.0)),
            mat=m_pupil, seg=14, ring=10, parent=head_pivot,
        )
        # Catchlight
        _make_sphere(
            f"{name}_Catch_{side}",
            radius=0.011, scale=(1.0, 0.5, 1.0),
            loc=(sx * eye_x + 0.013, -0.308, eye_z + 0.014),
            mat=m_eye_w, seg=10, ring=8, parent=head_pivot,
        )

    # Articulated 3D eyebrows
    brow_configs = {
        "neutral":   ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "shocked":   ((0.04, 0.0, 0.25), (0.04, 0.0, -0.25)),
        "wide_eyed": ((0.045, 0.0, 0.22), (0.045, 0.0, -0.22)),
        "panicked":  ((0.035, 0.0, -0.38), (0.035, 0.0, 0.38)),
        "smug":      ((-0.012, 0.0, 0.20), (0.025, 0.0, -0.18)),
        "laughing":  ((0.03, 0.0, 0.20), (0.03, 0.0, -0.20)),
        "confused":  ((0.035, 0.0, 0.28), (-0.015, 0.0, -0.18)),
        "deadpan":   ((-0.02, 0.0, 0.0), (-0.02, 0.0, 0.0)),
    }
    bl_cfg, br_cfg = brow_configs.get(expression, brow_configs["neutral"])
    brows = []
    for sx, side, cfg in ((-1, "L", bl_cfg), (1, "R", br_cfg)):
        dz, _, tilt = cfg
        brow = _make_capsule(
            f"{name}_Brow_{side}",
            radius=0.017, depth=0.118,
            loc=(sx * eye_x, -0.312, 0.178 + dz),
            rot=(0.0, math.pi / 2.0 + tilt, 0.0),
            mat=m_hair, seg=12, parent=head_pivot,
        )
        brows.append(brow)

    # Expressive 3D mouth
    mouth_pivot = bpy.data.objects.new(f"{name}_MouthPivot", None)
    mouth_pivot.location = (0.0, -0.282, -0.135)
    mouth_pivot.parent = head_pivot
    _link(mouth_pivot)

    open_amt = max(0.0, min(1.0, mouth_open))
    if expression == "shocked":
        m_obj = _make_sphere(f"{name}_Mouth", radius=0.068, scale=(0.95, 0.38, 1.15 + open_amt * 0.25), mat=m_mouth, parent=mouth_pivot)
    elif expression == "panicked":
        m_obj = _make_sphere(f"{name}_Mouth", radius=0.072, scale=(1.25, 0.35, 0.78 + open_amt * 0.32), mat=m_mouth, parent=mouth_pivot)
        _make_sphere(f"{name}_Teeth", radius=0.048, scale=(1.35, 0.3, 0.32), loc=(0.0, -0.012, 0.028), mat=m_eye_w, parent=mouth_pivot)
    elif expression == "laughing":
        m_obj = _make_sphere(f"{name}_Mouth", radius=0.082, scale=(1.32, 0.36, 0.92 + open_amt * 0.28), mat=m_mouth, parent=mouth_pivot)
        _make_sphere(f"{name}_Tongue", radius=0.045, scale=(1.0, 0.45, 0.55), loc=(0.0, -0.015, -0.032), mat=m_tongue, parent=mouth_pivot)
    elif expression in ("smug",):
        m_obj = _make_capsule(
            f"{name}_Mouth", radius=0.015, depth=0.115,
            loc=(0.02, -0.012, 0.005), rot=(0.0, math.pi / 2.0 + 0.19, 0.0),
            mat=m_mouth, parent=mouth_pivot,
        )
    elif expression == "deadpan":
        m_obj = _make_capsule(
            f"{name}_Mouth", radius=0.013, depth=0.125,
            loc=(0.0, -0.012, 0.0), rot=(0.0, math.pi / 2.0, 0.0),
            mat=m_mouth, parent=mouth_pivot,
        )
    elif expression == "confused":
        m_obj = _make_capsule(
            f"{name}_Mouth", radius=0.014, depth=0.105,
            loc=(0.01, -0.012, 0.0), rot=(0.0, math.pi / 2.0 - 0.18, 0.0),
            mat=m_mouth, parent=mouth_pivot,
        )
    else:
        sx_m = 1.0 + open_amt * 0.2
        sz_m = 0.24 + open_amt * 0.72
        m_obj = _make_sphere(f"{name}_Mouth", radius=0.062, scale=(sx_m, 0.36, sz_m), mat=m_mouth, parent=mouth_pivot)

    # 3D sweat drops (for panicked / stressed beats)
    sweat_objs = []
    if sweat or expression == "panicked":
        for idx, sl in enumerate([(0.295, -0.14, 0.15), (0.34, -0.09, 0.04)]):
            drop = _make_sphere(
                f"{name}_Sweat_{idx}",
                radius=0.036 if idx == 0 else 0.026,
                scale=(0.75, 0.75, 1.35),
                loc=sl,
                rot=(0.0, -0.25, 0.0),
                mat=m_sweat, seg=14, ring=10, parent=head_pivot,
            )
            sweat_objs.append(drop)

    # Thin articulated 3D arms (shoulder -> elbow -> hand)
    arm_poses = {
        "standing":       ((-0.26, 0.0, 0.38), (-0.36, -0.04, 0.19), (-0.31, -0.12, 0.03),
                           (0.26, 0.0, 0.38),  (0.36, -0.04, 0.19),  (0.31, -0.12, 0.03)),
        "holding_prop":   ((-0.26, 0.0, 0.38), (-0.39, -0.18, 0.26), (-0.28, -0.44, 0.38),
                           (0.26, 0.0, 0.38),  (0.41, -0.20, 0.28),  (0.30, -0.48, 0.44)),
        "signing":        ((-0.26, 0.0, 0.38), (-0.34, -0.22, 0.22), (-0.18, -0.42, 0.20),
                           (0.26, 0.0, 0.38),  (0.36, -0.24, 0.24),  (0.18, -0.48, 0.20)),
        "panicking":      ((-0.26, 0.0, 0.38), (-0.42, -0.12, 0.56), (-0.32, -0.16, 0.86),
                           (0.26, 0.0, 0.38),  (0.42, -0.12, 0.56),  (0.32, -0.16, 0.86)),
        "buried_checks":  ((-0.26, 0.0, 0.38), (-0.44, -0.15, 0.54), (-0.36, -0.22, 0.80),
                           (0.26, 0.0, 0.38),  (0.44, -0.15, 0.54),  (0.38, -0.24, 0.78)),
        "laughing":       ((-0.26, 0.0, 0.38), (-0.40, -0.12, 0.24), (-0.24, -0.28, 0.22),
                           (0.26, 0.0, 0.38),  (0.42, -0.14, 0.44),  (0.38, -0.32, 0.62)),
        "staring_calc":   ((-0.26, 0.0, 0.38), (-0.38, -0.20, 0.24), (-0.18, -0.44, 0.32),
                           (0.26, 0.0, 0.38),  (0.38, -0.20, 0.24),  (0.18, -0.44, 0.32)),
        "wide_eyed":      ((-0.26, 0.0, 0.38), (-0.42, -0.10, 0.36), (-0.34, -0.26, 0.58),
                           (0.26, 0.0, 0.38),  (0.42, -0.10, 0.36),  (0.34, -0.26, 0.58)),
        "smirk":          ((-0.26, 0.0, 0.38), (-0.38, 0.02, 0.21),  (-0.24, -0.16, 0.14),
                           (0.26, 0.0, 0.38),  (0.42, -0.06, 0.26),  (0.30, -0.24, 0.42)),
    }
    ap = arm_poses.get(pose, arm_poses["standing"])
    ls, le, lh, rs, re_, rh = ap
    # Upper sleeves in hoodie yellow, forearm thin charcoal limb + rounded skin/charcoal hand
    _make_limb_segment(f"{name}_Sleeve_L", ls, le, radius=0.056, mat=m_hoodie, parent=torso_pivot)
    _make_sphere(f"{name}_Cuff_L", radius=0.058, loc=le, mat=m_hoodie_dark, seg=12, ring=8, parent=torso_pivot)
    _make_limb_segment(f"{name}_Forearm_L", le, lh, radius=0.030, mat=m_limb, parent=torso_pivot)
    _make_sphere(f"{name}_Hand_L", radius=0.048, loc=lh, mat=m_limb, seg=14, ring=10, parent=torso_pivot)

    _make_limb_segment(f"{name}_Sleeve_R", rs, re_, radius=0.056, mat=m_hoodie, parent=torso_pivot)
    _make_sphere(f"{name}_Cuff_R", radius=0.058, loc=re_, mat=m_hoodie_dark, seg=12, ring=8, parent=torso_pivot)
    _make_limb_segment(f"{name}_Forearm_R", re_, rh, radius=0.030, mat=m_limb, parent=torso_pivot)
    _make_sphere(f"{name}_Hand_R", radius=0.048, loc=rh, mat=m_limb, seg=14, ring=10, parent=torso_pivot)

    # Legs & sneakers (flush at z=0 in root space)
    for sx, side in ((-1, "L"), (1, "R")):
        hip = (sx * 0.115, 0.0, 0.62 + crouch)
        knee = (sx * 0.125, -0.02, 0.32 + crouch * 0.5)
        ankle = (sx * 0.135, 0.0, 0.06)
        if pose != "buried_checks":
            _make_limb_segment(f"{name}_LegU_{side}", hip, knee, radius=0.034, mat=m_limb, parent=root)
            _make_limb_segment(f"{name}_LegL_{side}", knee, ankle, radius=0.030, mat=m_limb, parent=root)
            _make_sphere(f"{name}_Shoe_{side}", radius=0.068, scale=(0.95, 1.48, 0.72), loc=(sx * 0.135, -0.055, 0.055), mat=m_shoe, seg=16, ring=10, parent=root)
            _make_sphere(f"{name}_Sole_{side}", radius=0.068, scale=(0.98, 1.52, 0.25), loc=(sx * 0.135, -0.055, 0.017), mat=m_sole, seg=14, ring=8, parent=root)

    return {
        "root": root,
        "torso_pivot": torso_pivot,
        "head_pivot": head_pivot,
        "mouth_pivot": mouth_pivot,
        "mouth": m_obj,
        "sweat": sweat_objs,
        "left_hand_local": lh,
        "right_hand_local": rh,
    }


def animate_pip_living(rig: dict, f_start: int, f_end: int, mouth_envelope: list[float] | None = None, base_z: float = 0.0, excited: bool = False):
    """Add smooth breathing, subtle head life motion, and 30fps RMS mouth sync."""
    torso = rig["torso_pivot"]
    head = rig["head_pivot"]
    mouth_p = rig["mouth_pivot"]
    base_torso_z = torso.location.z
    base_head_rx, base_head_ry, base_head_rz = head.rotation_euler

    step = max(1, (f_end - f_start) // 18)
    for f in range(f_start, f_end + 1, 2):
        t = (f - f_start) / 30.0
        bob = math.sin(t * (4.2 if excited else 2.2)) * (0.018 if excited else 0.010)
        torso.location.z = base_torso_z + bob
        torso.keyframe_insert("location", index=2, frame=f)

        head.rotation_euler = (
            base_head_rx + math.sin(t * 1.7) * (0.055 if excited else 0.03),
            base_head_ry + math.sin(t * 1.1) * 0.035,
            base_head_rz + math.cos(t * 0.9) * 0.05,
        )
        head.keyframe_insert("rotation_euler", frame=f)

        if mouth_envelope and 0 <= f - 1 < len(mouth_envelope):
            m_val = mouth_envelope[f - 1]
            mouth_p.scale = (1.0 + m_val * 0.14, 1.0, 0.72 + m_val * 0.65)
            mouth_p.keyframe_insert("scale", frame=f)
