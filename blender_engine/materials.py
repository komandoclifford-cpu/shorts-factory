"""
Stylized PBR Material Library for True-3D Blender Shorts (Blender 4.0 compatible).
Soft matte/satin shading, crisp specular accents, procedural bump/color variation,
and clean emissive practicals matching .agents/skills/viral-3d-short/3d_style_bible.md.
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
    roughness: float = 0.5,
    metallic: float = 0.0,
    specular: float = 0.5,
    coat: float = 0.0,
    sheen: float = 0.0,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    noise_scale: float = 0.0,
    noise_bump: float = 0.0,
    color_var: float = 0.0,
) -> bpy.types.Material:
    """Create or return a cached stylized Principled BSDF material."""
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

    base_rgba = hex_to_rgba(color_hex, alpha)
    _set_input(bsdf, "Base Color", base_rgba)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), specular)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_input(bsdf, ("Sheen Weight", "Sheen"), sheen)

    if alpha < 1.0:
        _set_input(bsdf, "Alpha", alpha)
        mat.blend_method = "BLEND"
        if hasattr(mat, "shadow_method"):
            mat.shadow_method = "NONE"

    if emission_hex and emission_strength > 0.0:
        _set_input(bsdf, ("Emission Color", "Emission"), hex_to_rgba(emission_hex, 1.0))
        _set_input(bsdf, "Emission Strength", emission_strength)

    if noise_scale > 0.0 and (noise_bump > 0.0 or color_var > 0.0):
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-680, 0)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-440, 0)
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 5.0
        noise.inputs["Roughness"].default_value = 0.55
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        if color_var > 0.0:
            dark = tuple(max(0.0, c * (1.0 - color_var)) for c in base_rgba[:3]) + (1.0,)
            light = tuple(min(1.0, c * (1.0 + color_var * 0.7)) for c in base_rgba[:3]) + (1.0,)
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.location = (-160, 140)
            ramp.color_ramp.elements[0].position = 0.28
            ramp.color_ramp.elements[0].color = dark
            ramp.color_ramp.elements[1].position = 0.74
            ramp.color_ramp.elements[1].color = light
            nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        if noise_bump > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (-120, -180)
            bump.inputs["Strength"].default_value = noise_bump
            bump.inputs["Distance"].default_value = 0.02
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_wood_mat(name: str, color_a: str = "#6B4126", color_b: str = "#472916", roughness: float = 0.36) -> bpy.types.Material:
    """Procedural warm polished wood grain shader."""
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
    tc.location = (-780, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-580, 0)
    mp.inputs["Scale"].default_value = (1.6, 8.5, 1.6)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-360, 80)
    wave.wave_type = "BANDS"
    wave.inputs["Scale"].default_value = 2.6
    wave.inputs["Distortion"].default_value = 6.5
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-80, 140)
    ramp.color_ramp.elements[0].color = hex_to_rgba(color_b)
    ramp.color_ramp.elements[1].color = hex_to_rgba(color_a)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -160)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.28)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.55)
    return mat


def make_emissive(name: str, color_hex: str, strength: float = 4.0) -> bpy.types.Material:
    """Clean glowing emissive material for flames, bulbs, highlights, glowing deeds."""
    return make_pbr(
        name=name,
        color_hex=color_hex,
        roughness=0.25,
        emission_hex=color_hex,
        emission_strength=strength,
    )


def make_glass(name: str, tint_hex: str = "#DDEEFF", alpha: float = 0.22, roughness: float = 0.08) -> bpy.types.Material:
    """Crisp reflective lens/window glass compatible with EEVEE & Cycles."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = make_pbr(
        name=name,
        color_hex=tint_hex,
        roughness=roughness,
        specular=0.95,
        coat=0.85,
        alpha=alpha,
    )
    return mat
