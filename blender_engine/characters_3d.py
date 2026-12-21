"""
Distinct 3D Supporting Characters for shorts-factory.
NEVER reuse a frozen generic blue dummy! Each character has a unique silhouette,
hair sculpt, outfit color palette, facial details, and props.
"""

import math
import bpy
from .materials import make_pbr, make_glass
from .pip_3d import _link, _make_sphere, _make_capsule, _make_limb_segment, _make_torus


def build_jeanne_3d(
    name: str = "Jeanne",
    location=(0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    scale: float = 1.0,
    pose: str = "balcony_wave",
) -> dict:
    """
    Elderly French woman (Jeanne Calment inspired original stylized 3D character):
    - Silver-white sculpted hair & cozy back bun
    - Small round gold spectacles
    - Lavender/plum floral cardigan over cream blouse + pearl necklace
    - Warm cheerful smile & rosy cheeks
    - Poses: 'balcony_wave' | 'cafe_chocolate'
    """
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)
    root.scale = (scale, scale, scale)
    _link(root)

    m_cardigan = make_pbr("Jeanne_Cardigan", "#8B6CA8", roughness=0.64, sheen=0.42, noise_scale=32.0, noise_bump=0.05, color_var=0.08)
    m_blouse = make_pbr("Jeanne_Blouse", "#FAF3E6", roughness=0.58, sheen=0.25)
    m_skirt = make_pbr("Jeanne_Skirt", "#49546E", roughness=0.68, sheen=0.2)
    m_skin = make_pbr("Jeanne_Skin", "#F2DCC6", roughness=0.48, sheen=0.15)
    m_cheek = make_pbr("Jeanne_Cheek", "#E89999", roughness=0.55)
    m_hair = make_pbr("Jeanne_Hair", "#E4E6EC", roughness=0.54, sheen=0.32, specular=0.4)
    m_gold = make_pbr("Jeanne_Gold", "#D9B04C", roughness=0.24, metallic=0.92)
    m_pearl = make_pbr("Jeanne_Pearl", "#FFFDF8", roughness=0.16, specular=0.9, coat=0.7)
    m_eye = make_pbr("Jeanne_Eye", "#1B1A22", roughness=0.14, specular=0.9, coat=0.7)
    m_mouth = make_pbr("Jeanne_Mouth", "#9E3B4A", roughness=0.44)
    m_limb = make_pbr("Jeanne_Limb", "#26232B", roughness=0.52)
    m_shoe = make_pbr("Jeanne_Shoe", "#4A3128", roughness=0.44)
    m_flower = make_pbr("Jeanne_Flower", "#FFD6E0", roughness=0.5)
    m_lens = make_glass("Jeanne_Lens", "#EEF5FF", alpha=0.15, roughness=0.06)

    seated = pose == "cafe_chocolate"
    z_off = -0.14 if seated else 0.0

    torso_pivot = bpy.data.objects.new(f"{name}_TorsoPivot", None)
    torso_pivot.location = (0.0, 0.0, 0.56 + z_off)
    torso_pivot.parent = root
    _link(torso_pivot)

    # Cozy cardigan torso
    torso = _make_capsule(
        f"{name}_Torso", radius=0.255, depth=0.33,
        loc=(0.0, 0.0, 0.24), mat=m_cardigan, seg=24, parent=torso_pivot,
    )
    torso.scale = (1.02, 0.88, 1.0)

    # Cream blouse front panel
    _make_sphere(
        f"{name}_Blouse", radius=0.16, scale=(0.62, 0.42, 1.35),
        loc=(0.0, -0.195, 0.28), mat=m_blouse, parent=torso_pivot,
    )
    # Little floral brooches/buttons on cardigan
    for fx, fz in [(-0.14, 0.26), (0.14, 0.28), (-0.11, 0.14), (0.12, 0.13)]:
        _make_sphere(f"{name}_Floral_{fx}_{fz}", radius=0.028, scale=(1.0, 0.5, 1.0), loc=(fx, -0.225, fz), mat=m_flower, parent=torso_pivot)

    # Pearl necklace
    for i in range(9):
        ang = math.radians(-68 + i * 17)
        px = math.sin(ang) * 0.155
        py = -math.cos(ang) * 0.14 - 0.05
        _make_sphere(f"{name}_Pearl_{i}", radius=0.022, loc=(px, py, 0.455), mat=m_pearl, seg=10, ring=8, parent=torso_pivot)

    # Pleated skirt
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.30, radius2=0.23, depth=0.34, location=(0.0, 0.0, 0.44 + z_off))
    skirt = bpy.context.active_object
    skirt.name = f"{name}_Skirt"
    bpy.ops.object.shade_smooth()
    skirt.data.materials.append(m_skirt)
    skirt.parent = root

    # Head
    head_pivot = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head_pivot.location = (0.0, -0.01, 0.74)
    head_pivot.parent = torso_pivot
    _link(head_pivot)

    _make_sphere(f"{name}_Head", radius=0.285, scale=(1.02, 0.94, 0.97), mat=m_skin, seg=28, ring=18, parent=head_pivot)

    # Silver hair waves + iconic top-back bun
    _make_sphere(f"{name}_HairCap", radius=0.298, scale=(1.05, 0.98, 0.76), loc=(0.0, 0.05, 0.11), rot=(-0.22, 0, 0), mat=m_hair, parent=head_pivot)
    for sx in (-1, 1):
        _make_sphere(f"{name}_HairWave_{sx}", radius=0.14, scale=(0.65, 0.85, 0.82), loc=(sx * 0.24, -0.06, 0.11), mat=m_hair, parent=head_pivot)
    _make_sphere(f"{name}_HairBun", radius=0.145, scale=(1.05, 0.92, 0.92), loc=(0.0, 0.24, 0.19), mat=m_hair, parent=head_pivot)
    # Gold hairpin
    _make_capsule(f"{name}_HairPin", radius=0.012, depth=0.22, loc=(0.02, 0.24, 0.22), rot=(0.2, 0.85, 0.0), mat=m_gold, parent=head_pivot)

    # Warm eyes & small round gold glasses
    for sx in (-1, 1):
        _make_sphere(f"{name}_Eye_{sx}", radius=0.036, scale=(1.0, 0.5, 1.0), loc=(sx * 0.105, -0.268, 0.03), mat=m_eye, parent=head_pivot)
        _make_sphere(f"{name}_Cheek_{sx}", radius=0.048, scale=(1.1, 0.3, 0.75), loc=(sx * 0.16, -0.242, -0.06), mat=m_cheek, parent=head_pivot)
        _make_torus(
            f"{name}_Spec_{sx}", major_r=0.072, minor_r=0.010,
            loc=(sx * 0.105, -0.292, 0.03), rot=(math.pi / 2.0, 0.0, 0.0),
            mat=m_gold, parent=head_pivot,
        )
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.066, depth=0.005, location=(sx * 0.105, -0.288, 0.03), rotation=(math.pi / 2.0, 0, 0))
        lens = bpy.context.active_object
        lens.data.materials.append(m_lens)
        lens.parent = head_pivot
    _make_limb_segment(f"{name}_SpecBridge", (-0.035, -0.292, 0.035), (0.035, -0.292, 0.035), radius=0.009, mat=m_gold, parent=head_pivot)

    # Cheerful gentle smile
    _make_torus(
        f"{name}_Smile", major_r=0.065, minor_r=0.014,
        loc=(0.0, -0.265, -0.08), rot=(math.pi / 2.0, 0.0, 0.0),
        mat=m_mouth, parent=head_pivot,
    )
    smile = bpy.data.objects[f"{name}_Smile"]
    smile.scale = (1.05, 0.55, 0.55)

    # Arms
    if pose == "balcony_wave":
        _make_limb_segment(f"{name}_SleeveL", (-0.25, 0.0, 0.36), (-0.36, -0.10, 0.22), radius=0.05, mat=m_cardigan, parent=torso_pivot)
        _make_limb_segment(f"{name}_ArmL", (-0.36, -0.10, 0.22), (-0.28, -0.28, 0.18), radius=0.026, mat=m_limb, parent=torso_pivot)
        _make_sphere(f"{name}_HandL", radius=0.042, loc=(-0.28, -0.28, 0.18), mat=m_skin, parent=torso_pivot)

        _make_limb_segment(f"{name}_SleeveR", (0.25, 0.0, 0.36), (0.40, -0.14, 0.48), radius=0.05, mat=m_cardigan, parent=torso_pivot)
        _make_limb_segment(f"{name}_ArmR", (0.40, -0.14, 0.48), (0.46, -0.22, 0.78), radius=0.026, mat=m_limb, parent=torso_pivot)
        _make_sphere(f"{name}_HandR", radius=0.046, loc=(0.46, -0.22, 0.78), mat=m_skin, parent=torso_pivot)
    else:  # cafe_chocolate
        _make_limb_segment(f"{name}_SleeveL", (-0.25, 0.0, 0.36), (-0.36, -0.20, 0.20), radius=0.05, mat=m_cardigan, parent=torso_pivot)
        _make_limb_segment(f"{name}_ArmL", (-0.36, -0.20, 0.20), (-0.20, -0.40, 0.26), radius=0.026, mat=m_limb, parent=torso_pivot)
        _make_sphere(f"{name}_HandL", radius=0.042, loc=(-0.20, -0.40, 0.26), mat=m_skin, parent=torso_pivot)

        _make_limb_segment(f"{name}_SleeveR", (0.25, 0.0, 0.36), (0.36, -0.18, 0.28), radius=0.05, mat=m_cardigan, parent=torso_pivot)
        _make_limb_segment(f"{name}_ArmR", (0.36, -0.18, 0.28), (0.14, -0.42, 0.56), radius=0.026, mat=m_limb, parent=torso_pivot)
        _make_sphere(f"{name}_HandR", radius=0.042, loc=(0.14, -0.42, 0.56), mat=m_skin, parent=torso_pivot)

    # Legs (if standing)
    if not seated:
        for sx in (-1, 1):
            _make_limb_segment(f"{name}_Leg_{sx}", (sx * 0.11, 0.0, 0.35), (sx * 0.12, 0.0, 0.05), radius=0.028, mat=m_limb, parent=root)
            _make_sphere(f"{name}_Shoe_{sx}", radius=0.06, scale=(0.95, 1.35, 0.65), loc=(sx * 0.12, -0.04, 0.04), mat=m_shoe, parent=root)

    return {"root": root, "torso_pivot": torso_pivot, "head_pivot": head_pivot}


def build_lawyer_or_judge_3d(
    name: str = "Lawyer",
    location=(0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    scale: float = 1.0,
    is_judge: bool = False,
) -> dict:
    """Reusable distinct 3D supporting character (charcoal suit or dark judicial robe)."""
    root = bpy.data.objects.new(name, None)
    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)
    root.scale = (scale, scale, scale)
    _link(root)

    m_suit = make_pbr("Judge_Robe" if is_judge else "Lawyer_Suit", "#1E222E" if is_judge else "#2D384C", roughness=0.58, sheen=0.25)
    m_shirt = make_pbr("Sup_Shirt", "#F4F4F6", roughness=0.52)
    m_tie = make_pbr("Sup_Tie", "#A62B38", roughness=0.45)
    m_skin = make_pbr("Sup_Skin", "#EED4BE", roughness=0.48)
    m_hair = make_pbr("Sup_Hair", "#3E342F", roughness=0.52)
    m_limb = make_pbr("Sup_Limb", "#1A1D26", roughness=0.5)

    torso = _make_capsule(f"{name}_Torso", radius=0.265, depth=0.38 if is_judge else 0.34, loc=(0, 0, 0.80), mat=m_suit, parent=root)
    _make_sphere(f"{name}_Collar", radius=0.14, scale=(0.8, 0.45, 0.9), loc=(0, -0.20, 0.95), mat=m_shirt, parent=root)
    if not is_judge:
        _make_capsule(f"{name}_Tie", radius=0.028, depth=0.24, loc=(0, -0.23, 0.82), mat=m_tie, parent=root)
    _make_sphere(f"{name}_Head", radius=0.285, loc=(0, -0.01, 1.32), mat=m_skin, parent=root)
    _make_sphere(f"{name}_Hair", radius=0.295, scale=(1.04, 0.98, 0.72), loc=(0, 0.04, 1.43), mat=m_hair, parent=root)
    for sx in (-1, 1):
        _make_limb_segment(f"{name}_Leg_{sx}", (sx * 0.12, 0, 0.56), (sx * 0.13, 0, 0.05), radius=0.032, mat=m_limb, parent=root)
        _make_limb_segment(f"{name}_Arm_{sx}", (sx * 0.27, 0, 0.92), (sx * 0.34, -0.1, 0.58), radius=0.04, mat=m_suit, parent=root)
    return {"root": root, "torso": torso}
