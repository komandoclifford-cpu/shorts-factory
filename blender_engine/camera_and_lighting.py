"""
Camera, Depth-of-Field & Lighting Rig following .agents/skills/viral-3d-short/3d_style_bible.md.
- True 9:16 vertical camera with thin-lens DOF (softly blurred background)
- One strong directional warm side key light + cool blue-violet fill + edge rim
- Deep night-blue pivot lighting + single golden spotlight cone for Shots 7-8
- Smooth 1-job-per-shot camera moves (push-in, orbital arc, crane up, glide, impact shake)
"""

import math
import bpy
import mathutils
from .materials import hex_to_rgba


def configure_render(scene: bpy.types.Scene, width: int = 720, height: int = 1280, samples: int = 12, engine: str = "BLENDER_EEVEE"):
    """Configure crisp, fast headless 9:16 render settings."""
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.view_settings.view_transform = "Filmic"
    try:
        scene.view_settings.look = "Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15

    scene.render.engine = engine
    if engine == "BLENDER_EEVEE":
        e = scene.eevee
        e.taa_render_samples = samples
        e.taa_samples = samples
        e.use_gtao = False
        e.use_bloom = True
        e.bloom_threshold = 1.05
        e.bloom_intensity = 0.08
        e.bloom_radius = 5.0
        e.use_soft_shadows = True
        e.shadow_cube_size = "512"
        e.shadow_cascade_size = "1024"
        e.use_ssr = False
    else:
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 2


def _add_light(name: str, ltype: str, loc, rot_deg=(0, 0, 0), energy: float = 100.0, color_hex: str = "#FFFFFF", size: float = 1.0, spot_deg: float = 45.0, blend: float = 0.35, shadow: bool = True):
    data = bpy.data.lights.new(name=name, type=ltype)
    data.energy = energy
    data.color = hex_to_rgba(color_hex)[:3]
    if ltype == "SUN":
        data.angle = math.radians(size)
    elif ltype == "AREA":
        data.size = size
    elif ltype == "SPOT":
        data.spot_size = math.radians(spot_deg)
        data.spot_blend = blend
        data.shadow_soft_size = size
    elif ltype == "POINT":
        data.shadow_soft_size = size
    data.use_shadow = shadow

    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _aim_object(obj: bpy.types.Object, target):
    direction = mathutils.Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_lighting(scene: bpy.types.Scene, preset: str = "warm_day", hero_target=(0.0, 0.0, 1.0)):
    """
    Apply cinematic warm-key + cool-fill + rim lighting presets from 3d_style_bible.md.
    Presets: 'warm_day' | 'warm_sunset' | 'moody_dim' | 'night_blue'
    """
    world = bpy.data.worlds.new(f"World_{preset}")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")

    if preset == "warm_day":
        bg.inputs[0].default_value = hex_to_rgba("#3E6AA8")
        bg.inputs[1].default_value = 0.72
        key = _add_light("KeySun", "SUN", (-3.8, -6.4, 6.2), energy=4.4, color_hex="#FFE8C2", size=2.4)
        _aim_object(key, hero_target)
        fill = _add_light("CoolFill", "AREA", (5.0, -3.5, 4.2), energy=155.0, color_hex="#8BA9E8", size=5.5, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("RimLight", "SPOT", (-3.2, 4.8, 5.2), energy=620.0, color_hex="#FFDFA8", size=0.8, spot_deg=68.0)
        _aim_object(rim, hero_target)

    elif preset == "warm_sunset":
        bg.inputs[0].default_value = hex_to_rgba("#463870")
        bg.inputs[1].default_value = 0.58
        key = _add_light("KeySun", "SUN", (-4.8, -5.0, 3.6), energy=4.6, color_hex="#FFB060", size=2.8)
        _aim_object(key, hero_target)
        fill = _add_light("VioletFill", "AREA", (5.0, -4.0, 4.0), energy=125.0, color_hex="#828CD6", size=5.2, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("RimGold", "SPOT", (2.5, 5.2, 4.5), energy=680.0, color_hex="#FFCE80", size=0.8, spot_deg=64.0)
        _aim_object(rim, hero_target)

    elif preset == "moody_dim":
        bg.inputs[0].default_value = hex_to_rgba("#1E2945")
        bg.inputs[1].default_value = 0.42
        key = _add_light("DeskKey", "SPOT", (-2.6, -3.6, 4.4), energy=760.0, color_hex="#FFD496", size=0.6, spot_deg=58.0, blend=0.45)
        _aim_object(key, hero_target)
        fill = _add_light("SlateFill", "AREA", (4.5, -2.5, 3.4), energy=88.0, color_hex="#5E82BD", size=4.8, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("RedRim", "POINT", (1.2, 1.8, 2.8), energy=180.0, color_hex="#FF4747", size=0.6, shadow=False)

    else:  # night_blue (Shots 7 & 8 pivot!)
        bg.inputs[0].default_value = hex_to_rgba("#0B1A3D")
        bg.inputs[1].default_value = 0.40
        # ONE dramatic golden spotlight beam shining down on hero!
        key = _add_light("GoldSpotlight", "SPOT", (-1.4, -2.8, 6.0), energy=1650.0, color_hex="#FFD885", size=0.35, spot_deg=44.0, blend=0.40)
        _aim_object(key, hero_target)
        # Deep cool blue detective shadow fill
        fill = _add_light("NightBlueFill", "AREA", (4.6, -3.4, 3.4), energy=128.0, color_hex="#3E76DE", size=5.2, shadow=False)
        _aim_object(fill, hero_target)
        # Crisp icy-blue rim separating character from dark background
        rim = _add_light("NightRim", "SPOT", (-2.6, 4.6, 4.8), energy=640.0, color_hex="#73ADFF", size=0.7, spot_deg=60.0)
        _aim_object(rim, hero_target)


def create_camera(loc, target, lens_mm: float = 34.0, fstop: float = 3.2, dof: bool = True):
    """Create 9:16 vertical camera with subtle thin-lens Depth of Field."""
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.08
    cam_data.clip_end = 180.0
    cam_data.dof.use_dof = dof
    dist = (mathutils.Vector(target) - mathutils.Vector(loc)).length
    cam_data.dof.focus_distance = max(0.3, dist)
    cam_data.dof.aperture_fstop = fstop

    cam = bpy.data.objects.new("MainCamera", cam_data)
    cam.location = loc
    bpy.context.scene.collection.objects.link(cam)
    _aim_object(cam, target)
    bpy.context.scene.camera = cam

    # Create focus target empty for smooth tracking
    aim = bpy.data.objects.new("CameraAim", None)
    aim.location = target
    bpy.context.scene.collection.objects.link(aim)

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = aim
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    cam_data.dof.focus_object = aim

    return cam, aim


def _ease_in_out(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def animate_camera_move(
    cam: bpy.types.Object,
    aim: bpy.types.Object,
    f_start: int,
    f_end: int,
    loc_start,
    loc_end,
    tgt_start,
    tgt_end,
    orbit_deg: float = 0.0,
    shake_at_frame: int | None = None,
    shake_amp: float = 0.08,
):
    """Smooth 1-job-per-shot camera glide / push-in / orbital arc / impact shake."""
    p0 = mathutils.Vector(loc_start)
    p1 = mathutils.Vector(loc_end)
    t0 = mathutils.Vector(tgt_start)
    t1 = mathutils.Vector(tgt_end)

    span = max(1, f_end - f_start)
    sample_frames = set(range(f_start, f_end + 1, max(1, span // 20)))
    sample_frames.add(f_start)
    sample_frames.add(f_end)
    if shake_at_frame is not None:
        for df in range(-1, 10):
            sf = shake_at_frame + df
            if f_start <= sf <= f_end:
                sample_frames.add(sf)

    for f in sorted(sample_frames):
        u = _ease_in_out((f - f_start) / float(span))
        pos = p0.lerp(p1, u)
        tgt = t0.lerp(t1, u)

        if abs(orbit_deg) > 0.1:
            ang = math.radians(orbit_deg * (u - 0.5))
            rel = pos - tgt
            rot_m = mathutils.Matrix.Rotation(ang, 3, "Z")
            pos = tgt + (rot_m @ rel)

        if shake_at_frame is not None and 0 <= f - shake_at_frame <= 8:
            k = f - shake_at_frame
            decay = math.exp(-k * 0.45)
            sgn = 1.0 if k % 2 == 0 else -1.0
            pos = pos + mathutils.Vector((sgn * shake_amp * decay * 0.6, 0.0, sgn * shake_amp * decay))
            tgt = tgt + mathutils.Vector((0.0, 0.0, sgn * shake_amp * decay * 0.5))

        cam.location = pos
        aim.location = tgt
        cam.keyframe_insert("location", frame=f)
        aim.keyframe_insert("location", frame=f)
