import bpy, math
from pathlib import Path

def setup_studio_cycles(width: int = 720, height: int = 1280, fps: int = 30, samples: int = 32):
    """Studio Cycles + OpenImageDenoise + AgX High Contrast + clean compositor finishing."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps

    # Color management: AgX High Contrast (cinematic, never washed-out or pure black)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15

    # Enable Compositor subtle film polish (bloom on highlights + subtle color balance)
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.4
    glare.mix = -0.75
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

def set_world_hdri(hdri_path: str, strength: float = 0.9, rot_z_deg: float = 0.0, tint_rgb=(1.0, 1.0, 1.0)):
    """Load real CC0 Poly Haven HDRI sky for natural bounce lighting and clouds."""
    scene = bpy.context.scene
    if not scene.world:
        scene.world = bpy.data.worlds.new("StudioWorld")
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value[2] = math.radians(rot_z_deg)
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(Path(hdri_path).resolve()), check_existing=True)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.35
    mix.inputs[7].default_value = (*tint_rgb, 1.0)

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")

    nt.links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], mix.inputs[6])
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

def add_soft_studio_lights(mood: str = "warm"):
    """Soft AREA key + cool rim light so shadows are silky-smooth, never jagged."""
    moods = {
        "warm":      {"key_rgb": (1.0, 0.92, 0.78), "key_e": 320, "rim_rgb": (0.45, 0.65, 1.0), "rim_e": 110},
        "sunset":    {"key_rgb": (1.0, 0.62, 0.35), "key_e": 360, "rim_rgb": (0.42, 0.35, 0.85), "rim_e": 140},
        "nightBlue": {"key_rgb": (1.0, 0.88, 0.65), "key_e": 240, "rim_rgb": (0.18, 0.38, 1.0), "rim_e": 180},
    }
    cfg = moods.get(mood, moods["warm"])

    key_data = bpy.data.lights.new("KeyArea", type="AREA")
    key_data.energy = cfg["key_e"]
    key_data.size = 3.2
    key_data.color = cfg["key_rgb"]
    key_obj = bpy.data.objects.new("KeyArea", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (3.5, -3.0, 4.8)
    key_obj.rotation_euler = (math.radians(52), 0, math.radians(42))

    rim_data = bpy.data.lights.new("RimArea", type="AREA")
    rim_data.energy = cfg["rim_e"]
    rim_data.size = 2.5
    rim_data.color = cfg["rim_rgb"]
    rim_obj = bpy.data.objects.new("RimArea", rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (-3.2, 3.2, 3.2)
    rim_obj.rotation_euler = (math.radians(65), 0, math.radians(-135))
