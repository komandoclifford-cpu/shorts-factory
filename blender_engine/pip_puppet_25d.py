import bpy, math
from pathlib import Path

def _make_lit_cutout_plane(name: str, image_path: str, width: float, height: float, parent=None, loc=(0, 0, 0)):
    """Alpha-clipped 2.5D plane illuminated by real 3D Cycles lights and casting true soft shadows."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, height, 1.0)
    obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    if parent:
        obj.parent = parent

    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(Path(image_path).resolve()), check_existing=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.05
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    # Hard alpha clip: alpha > 0.15 -> 1.0 else 0.0 (zero faint rectangular border artifact)
    clip = nt.nodes.new("ShaderNodeMath")
    clip.operation = "GREATER_THAN"
    clip.inputs[1].default_value = 0.15
    nt.links.new(tex.outputs["Alpha"], clip.inputs[0])
    nt.links.new(clip.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj

def animate_damped_spring_move(obj, start_frame: int, end_frame: int, start_loc, end_loc, overshoot: float = 0.08):
    """Apply cartoon ease-out with subtle overshoot (12 principles of animation — never stiff linear slides)."""
    mid_frame = int(start_frame + (end_frame - start_frame) * 0.78)
    over_loc = [e + (e - s) * overshoot for s, e in zip(start_loc, end_loc)]

    obj.location = start_loc
    obj.keyframe_insert(data_path="location", frame=start_frame)
    obj.location = over_loc
    obj.keyframe_insert(data_path="location", frame=mid_frame)
    obj.location = end_loc
    obj.keyframe_insert(data_path="location", frame=end_frame)

def apply_idle_bounce(root_obj, start_frame: int, end_frame: int, amp: float = 0.025, period_frames: int = 16):
    """Subtle lively breathing/bounce on Pip's root rig so he feels alive on every frame."""
    base_z = root_obj.location.z
    for f in range(start_frame, end_frame + 1, 4):
        offset = math.sin((f / period_frames) * math.pi * 2.0) * amp
        root_obj.location.z = base_z + offset
        root_obj.keyframe_insert(data_path="location", index=2, frame=f)
