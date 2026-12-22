"""
Camera, Depth-of-Field & Soft Studio Lighting Rig (Cycles + OIDN + AgX High Contrast).
Permanent studio standard:
- Cycles CPU with OpenImageDenoise, adaptive sampling (0.05 threshold), AgX High Contrast
- Large soft AREA key lights (never harsh sun/point glare) + cool blue-purple fill/rim
- Deep night-blue world + single warm soft-edged overhead spotlight cone for reveal beats
- Smooth 1-job-per-shot camera moves with whip-in and accel-zoom curves
"""

import math
import bpy
import mathutils
from .materials import hex_to_rgba


def configure_render(
    scene: bpy.types.Scene,
    width: int = 720,
    height: int = 1280,
    samples: int = 32,
    engine: str = "CYCLES",
    threads: int = 0,
):
    """Configure crisp studio headless 9:16 Cycles + OIDN + AgX render settings."""
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # AgX High Contrast color management
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"

    look_prop = scene.view_settings.bl_rna.properties.get("look")
    if look_prop is not None:
        look_ids = [item.identifier for item in look_prop.enum_items]
        chosen = None
        if "AgX - High Contrast" in look_ids:
            chosen = "AgX - High Contrast"
        else:
            for lid in look_ids:
                if "High Contrast" in lid and "Very" not in lid:
                    chosen = lid
                    break
        if chosen is not None:
            try:
                scene.view_settings.look = chosen
            except Exception:
                pass
    scene.view_settings.exposure = 0.0

    scene.render.engine = engine
    if engine == "BLENDER_EEVEE":
        e = scene.eevee
        e.taa_render_samples = samples
        e.taa_samples = samples
        e.use_gtao = True
        e.use_bloom = True
        e.bloom_threshold = 1.05
        e.bloom_intensity = 0.08
        e.bloom_radius = 5.0
        e.use_soft_shadows = True
        e.shadow_cube_size = "512"
        e.shadow_cascade_size = "1024"
        e.use_ssr = False
    else:
        c = scene.cycles
        c.device = "CPU"
        c.samples = samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = 0.05
        c.adaptive_min_samples = min(4, samples)
        c.use_denoising = True
        try:
            c.denoiser = "OPENIMAGEDENOISE"
            c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            c.denoising_prefilter = "NONE"
        except Exception:
            pass
        c.max_bounces = 2
        c.diffuse_bounces = 1
        c.glossy_bounces = 1
        c.transmission_bounces = 1
        c.volume_bounces = 0
        c.transparent_max_bounces = 3
        c.use_fast_gi = True
        c.ao_bounces = 1
        c.ao_bounces_render = 1
        c.caustics_reflective = False
        c.caustics_refractive = False
        c.sample_clamp_indirect = 3.0
        scene.render.use_persistent_data = True
        if threads > 0:
            scene.render.threads_mode = "FIXED"
            scene.render.threads = threads


def _add_light(
    name: str,
    ltype: str,
    loc,
    rot_deg=(0, 0, 0),
    energy: float = 100.0,
    color_hex: str = "#FFFFFF",
    size: float = 2.0,
    spot_deg: float = 45.0,
    blend: float = 0.45,
    shadow: bool = True,
):
    data = bpy.data.lights.new(name=name, type=ltype)
    data.energy = energy
    data.color = hex_to_rgba(color_hex)[:3]
    if ltype == "SUN":
        data.angle = math.radians(size)
    elif ltype == "AREA":
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = size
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
    Soft studio AREA lighting presets (no harsh plastic glare or jagged shadows).
    Presets: 'warm_day' | 'warm_sunset' | 'moody_dim' | 'night_blue' |
             'space_mars' | 'space_sunlit' | 'space_dark_mars' |
             'mission_control' | 'desk_warm' | 'desk_cool'
    """
    world = bpy.data.worlds.new(f"World_{preset}")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")

    if preset == "warm_day":
        bg.inputs[0].default_value = hex_to_rgba("#4A7AC2")
        bg.inputs[1].default_value = 0.48
        key = _add_light("KeyArea", "AREA", (-4.2, -5.2, 6.2), energy=860.0, color_hex="#FFE7BD", size=4.2, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("CoolFill", "AREA", (5.2, -3.5, 4.2), energy=220.0, color_hex="#87A2E8", size=6.0, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("WarmRim", "AREA", (-2.6, 5.2, 5.0), energy=280.0, color_hex="#FFE4B8", size=2.6, shadow=False)
        _aim_object(rim, hero_target)

    elif preset == "warm_sunset":
        bg.inputs[0].default_value = hex_to_rgba("#4F3B78")
        bg.inputs[1].default_value = 0.42
        key = _add_light("KeyArea", "AREA", (-4.8, -4.6, 3.8), energy=820.0, color_hex="#FFB86B", size=4.4, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("VioletFill", "AREA", (5.2, -3.8, 4.0), energy=190.0, color_hex="#828CD6", size=5.6, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("RimGold", "AREA", (2.6, 5.2, 4.5), energy=290.0, color_hex="#FFCE80", size=2.8, shadow=False)
        _aim_object(rim, hero_target)

    elif preset == "space_mars":
        bg.inputs[0].default_value = hex_to_rgba("#050814")
        bg.inputs[1].default_value = 0.14
        key = _add_light("MarsKey", "AREA", (3.8, -1.8, -0.4), energy=780.0, color_hex="#FF7A40", size=3.8, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("SpaceFill", "AREA", (-4.5, -4.2, 3.6), energy=190.0, color_hex="#6895EB", size=4.5, shadow=False)
        _aim_object(fill, hero_target)
        hero = _add_light("HeroSoft", "AREA", (-1.8, -4.6, 2.2), energy=210.0, color_hex="#FFF1DA", size=3.2, shadow=False)
        _aim_object(hero, hero_target)

    elif preset == "space_sunlit":
        bg.inputs[0].default_value = hex_to_rgba("#060B1A")
        bg.inputs[1].default_value = 0.18
        key = _add_light("SunArea", "AREA", (-4.8, -3.6, 4.4), energy=840.0, color_hex="#FFF1D6", size=3.2, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("SpaceBlueFill", "AREA", (5.0, -3.2, 2.0), energy=175.0, color_hex="#6F9AE8", size=5.5, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("CrispRim", "AREA", (2.2, 5.2, 3.5), energy=240.0, color_hex="#A8CBFF", size=2.8, shadow=False)
        _aim_object(rim, hero_target)

    elif preset == "space_dark_mars":
        bg.inputs[0].default_value = hex_to_rgba("#04060F")
        bg.inputs[1].default_value = 0.10
        key = _add_light("DarkMarsRim", "AREA", (4.2, 1.0, 2.0), energy=680.0, color_hex="#FF5428", size=3.5, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("DeepBlueFill", "AREA", (-4.8, -3.4, 2.6), energy=105.0, color_hex="#304D8C", size=5.0, shadow=False)
        _aim_object(fill, hero_target)

    elif preset == "mission_control":
        bg.inputs[0].default_value = hex_to_rgba("#14203B")
        bg.inputs[1].default_value = 0.30
        key = _add_light("OverheadKey", "AREA", (-1.4, -3.2, 4.8), energy=460.0, color_hex="#DCEAFF", size=3.8, shadow=True)
        _aim_object(key, hero_target)
        holo = _add_light("HoloBounce", "AREA", (0.8, -0.8, 1.8), energy=180.0, color_hex="#4ED8FF", size=2.2, shadow=False)
        _aim_object(holo, hero_target)
        rim = _add_light("WarmRim", "AREA", (-3.0, 3.6, 3.6), energy=220.0, color_hex="#FFD8A0", size=2.8, shadow=False)
        _aim_object(rim, hero_target)

    elif preset == "desk_warm":
        bg.inputs[0].default_value = hex_to_rgba("#161A2C")
        bg.inputs[1].default_value = 0.24
        key = _add_light("WarmDeskKey", "AREA", (-1.6, -2.2, 3.1), energy=430.0, color_hex="#FFCB7A", size=1.9, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("CoolDeskFill", "AREA", (4.0, -3.0, 2.8), energy=130.0, color_hex="#5E73BA", size=5.0, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("DeskRim", "AREA", (2.0, 3.4, 3.2), energy=150.0, color_hex="#FF9C70", size=2.2, shadow=False)
        _aim_object(rim, hero_target)

    elif preset == "desk_cool":
        bg.inputs[0].default_value = hex_to_rgba("#0E1B36")
        bg.inputs[1].default_value = 0.26
        key = _add_light("CyanDeskKey", "AREA", (-1.8, -2.8, 3.6), energy=400.0, color_hex="#B8F2FF", size=2.6, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("WarmFaceFill", "AREA", (2.8, -3.6, 2.2), energy=295.0, color_hex="#FFE2B5", size=4.0, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("IceRim", "AREA", (-2.2, 3.8, 3.4), energy=175.0, color_hex="#68C8FF", size=2.4, shadow=False)
        _aim_object(rim, hero_target)

    elif preset == "moody_dim":
        bg.inputs[0].default_value = hex_to_rgba("#1A2540")
        bg.inputs[1].default_value = 0.30
        key = _add_light("DeskKey", "AREA", (-2.4, -3.4, 4.4), energy=520.0, color_hex="#FFD496", size=2.8, shadow=True)
        _aim_object(key, hero_target)
        fill = _add_light("SlateFill", "AREA", (4.5, -2.5, 3.4), energy=120.0, color_hex="#5E82BD", size=4.8, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("SoftRim", "AREA", (1.6, 3.0, 3.0), energy=160.0, color_hex="#FF7A66", size=2.2, shadow=False)
        _aim_object(rim, hero_target)

    else:  # night_blue ("You see..." detective spotlight)
        bg.inputs[0].default_value = hex_to_rgba("#081430")
        bg.inputs[1].default_value = 0.26
        # ONE dramatic warm overhead soft spotlight cone hitting the desk/rulers!
        key = _add_light(
            "GoldSpotlight",
            "SPOT",
            (-0.35, -0.9, 4.6),
            energy=950.0,
            color_hex="#FFD580",
            size=0.45,
            spot_deg=36.0,
            blend=0.55,
            shadow=True,
        )
        _aim_object(key, hero_target)
        fill = _add_light("NightBlueFill", "AREA", (4.6, -3.4, 3.4), energy=115.0, color_hex="#3666CC", size=5.5, shadow=False)
        _aim_object(fill, hero_target)
        rim = _add_light("NightRim", "AREA", (-2.8, 4.2, 4.2), energy=220.0, color_hex="#70A8FF", size=2.4, shadow=False)
        _aim_object(rim, hero_target)


def create_camera(loc, target, lens_mm: float = 34.0, fstop: float = 3.2, dof: bool = True):
    """Create 9:16 vertical camera with subtle thin-lens Depth of Field."""
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.08
    cam_data.clip_end = 220.0
    cam_data.dof.use_dof = dof
    dist = (mathutils.Vector(target) - mathutils.Vector(loc)).length
    cam_data.dof.focus_distance = max(0.3, dist)
    cam_data.dof.aperture_fstop = fstop

    cam = bpy.data.objects.new("MainCamera", cam_data)
    cam.location = loc
    bpy.context.scene.collection.objects.link(cam)
    _aim_object(cam, target)
    bpy.context.scene.camera = cam

    aim = bpy.data.objects.new("CameraAim", None)
    aim.location = target
    bpy.context.scene.collection.objects.link(aim)

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = aim
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    cam_data.dof.focus_object = aim

    return cam, aim


def _apply_ease(t: float, ease: str) -> float:
    t = max(0.0, min(1.0, t))
    if ease == "whip_in":
        return 1.0 - (1.0 - t) ** 4
    if ease == "accel_zoom":
        return t ** 2.2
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
    ease: str = "ease_in_out",
):
    """Smooth 1-job-per-shot camera glide / push-in / orbital arc / whip-in / accel-zoom."""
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
        u = _apply_ease((f - f_start) / float(span), ease)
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
