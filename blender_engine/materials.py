"""
Stylized PBR Material Library for True-3D Blender Shorts (Blender 4.2.5 Cycles + AgX).
Permanent studio standard:
- Matte/satin stylized PBR (roughness 0.55–0.85, zero shiny plastic glare)
- Fast GI Ambient Occlusion corner shading (no expensive per-hit ShaderNodeAmbientOcclusion)
- Fresnel rim_glow option for soft planetary atmospheric halos (zero transparent shell cost)
- Clean elongated noise wood grain (zero harsh wavy stripes)
- Image-mapped matte & emissive helpers for 3D monitors and ruler markings
"""

import bpy


def hex_to_rgba(hex_color: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    """Convert sRGB hex string (#RRGGBB) to linear RGBA tuple for Blender."""
    h = hex_color.lstrip("#")
    srgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (to_lin(srgb[0]), to_lin(srgb[1]), to_lin(srgb[2]), alpha)


def _set_input(node, names, value):
    if isinstance(names, str):
        names = (names,)
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def make_pbr(
    name: str,
    color_hex: str,
    roughness: float = 0.68,
    metallic: float = 0.0,
    specular: float = 0.35,
    coat: float = 0.0,
    sheen: float = 0.0,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
    rim_glow_hex: str | None = None,
    rim_glow_strength: float = 0.0,
    alpha: float = 1.0,
    noise_scale: float = 0.0,
    noise_bump: float = 0.0,
    color_var: float = 0.0,
    use_ao: bool = False,
    ao_distance: float = 0.45,
    ao_strength: float = 0.28,
) -> bpy.types.Material:
    """Create or return a cached matte/satin stylized Principled BSDF material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    base_rgba = hex_to_rgba(color_hex, alpha)
    _set_input(bsdf, "Base Color", base_rgba)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), specular)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_input(bsdf, ("Sheen Weight", "Sheen"), sheen)

    if alpha < 1.0:
        _set_input(bsdf, "Alpha", alpha)
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "shadow_method"):
            mat.shadow_method = "NONE"

    if rim_glow_hex and rim_glow_strength > 0.0:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.location = (-360, -280)
        lw.inputs["Blend"].default_value = 0.42
        pwr = nt.nodes.new("ShaderNodeMath")
        pwr.location = (-160, -280)
        pwr.operation = "POWER"
        pwr.inputs[1].default_value = 3.0
        mul = nt.nodes.new("ShaderNodeMath")
        mul.location = (20, -280)
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rim_glow_strength
        nt.links.new(lw.outputs["Facing"], pwr.inputs[0])
        nt.links.new(pwr.outputs["Value"], mul.inputs[0])
        _set_input(bsdf, ("Emission Color", "Emission"), hex_to_rgba(rim_glow_hex, 1.0))
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    elif emission_hex and emission_strength > 0.0:
        _set_input(bsdf, ("Emission Color", "Emission"), hex_to_rgba(emission_hex, 1.0))
        _set_input(bsdf, "Emission Strength", emission_strength)

    if noise_scale > 0.0 and (noise_bump > 0.0 or color_var > 0.0):
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-780, 0)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-540, 0)
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 4.0
        noise.inputs["Roughness"].default_value = 0.55
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        if color_var > 0.0:
            dark = tuple(max(0.0, c * (1.0 - color_var)) for c in base_rgba[:3]) + (1.0,)
            light = tuple(min(1.0, c * (1.0 + color_var * 0.65)) for c in base_rgba[:3]) + (1.0,)
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.location = (-280, 120)
            ramp.color_ramp.elements[0].position = 0.28
            ramp.color_ramp.elements[0].color = dark
            ramp.color_ramp.elements[1].position = 0.74
            ramp.color_ramp.elements[1].color = light
            nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        if noise_bump > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (-120, -140)
            bump.inputs["Strength"].default_value = noise_bump
            bump.inputs["Distance"].default_value = 0.015
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_wood_mat(
    name: str,
    color_a: str = "#6B462B",
    color_b: str = "#472D1A",
    roughness: float = 0.68,
) -> bpy.types.Material:
    """Clean elongated noise wood grain (zero harsh wavy stripes, matte/satin finish)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-660, 0)
    mp.inputs["Scale"].default_value = (1.8, 12.0, 1.8)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, 80)
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-220, 120)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = hex_to_rgba(color_b)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = hex_to_rgba(color_a)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-60, -160)
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.32)
    return mat


def make_emissive(name: str, color_hex: str, strength: float = 4.0) -> bpy.types.Material:
    """Clean glowing emissive material for flames, bulbs, highlights, glowing screens."""
    return make_pbr(
        name=name,
        color_hex=color_hex,
        roughness=0.55,
        emission_hex=color_hex,
        emission_strength=strength,
    )


def make_glass(name: str, tint_hex: str = "#DDEEFF", alpha: float = 0.22, roughness: float = 0.14) -> bpy.types.Material:
    """Crisp translucent glass compatible with Cycles & EEVEE."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = make_pbr(
        name=name,
        color_hex=tint_hex,
        roughness=roughness,
        specular=0.80,
        coat=0.35,
        alpha=alpha,
    )
    return mat


def make_image_emissive_mat(
    name: str,
    img_path: str,
    emit_strength: float = 2.2,
    roughness: float = 0.55,
) -> bpy.types.Material:
    """Map a crisp PIL-generated 2D graphic onto a glowing 3D monitor or display."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-220, 0)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.extension = "CLIP"
    tex.interpolation = "Linear"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    em_in = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if em_in is not None:
        nt.links.new(tex.outputs["Color"], em_in)
    _set_input(bsdf, "Emission Strength", emit_strength)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.25)
    return mat


def make_image_matte_mat(
    name: str,
    img_path: str,
    roughness: float = 0.65,
    metallic: float = 0.0,
) -> bpy.types.Material:
    """Map a crisp PIL-generated 2D texture (rulers, chalkboards) onto a matte 3D surface."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 0)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.extension = "EXTEND"
    tex.interpolation = "Linear"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.32)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    return mat
