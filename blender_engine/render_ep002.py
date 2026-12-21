"""
Blender 4.0 Shot Builder & Renderer for EP002 (True Cinematic 3D Jeanne Calment Short).
Invoked headless via:
  xvfb-run -a blender -b --python blender_engine/render_ep002.py -- --meta episodes/EP002/meta_3d.json --shot 1 --out-dir ... [--still-frame N] [--width 540 --height 960 --samples 8 --engine BLENDER_EEVEE]
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_engine.camera_and_lighting import (
    animate_camera_move,
    configure_render,
    create_camera,
    setup_lighting,
)
from blender_engine.characters_3d import build_jeanne_3d
from blender_engine.pip_3d import animate_pip_living, build_pip_3d
from blender_engine.props_3d import (
    build_deed_and_key_prop,
    build_french_street_set,
    build_law_office_set,
    build_money_and_mini_apt_set,
    build_night_courtroom_gavel_set,
    build_night_trophy_set,
    build_rising_chart_office_set,
    build_sunset_cafe_set,
    build_towering_cake_set,
)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build_shot(shot_id: int, f_start: int, f_end: int, meta: dict):
    reset_scene()
    scene = bpy.context.scene
    scene.frame_start = f_start
    scene.frame_end = f_end
    mouth_env = meta.get("mouthEnvelope", [])

    if shot_id == 1:
        # Hook: Low-angle sunlit French street. 3D Pip (shocked) holds glowing brass key & deed;
        # elderly Jeanne smiles down from sunny iron balcony above. Slow dramatic push-in.
        build_french_street_set()
        pip = build_pip_3d("Pip", location=(-0.38, -0.35, 0.0), rotation_z=0.18, scale=0.98, expression="shocked", pose="holding_prop")
        build_deed_and_key_prop(parent=pip["torso_pivot"], loc=(0.02, -0.52, 0.25))
        animate_pip_living(pip, f_start, f_end, mouth_env, excited=True)

        jeanne = build_jeanne_3d("Jeanne", location=(0.28, 2.72, 2.76), rotation_z=-0.12, scale=0.92, pose="balcony_wave")
        # Gentle waving arm motion for Jeanne
        j_head = jeanne["head_pivot"]
        j_head.rotation_euler = (0.28, 0.0, 0.0)
        setup_lighting(scene, "warm_day", hero_target=(-0.1, 0.2, 1.45))
        cam, aim = create_camera((-0.05, -3.55, 0.92), (0.02, 0.9, 1.85), lens_mm=28.0, fstop=4.5, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.05, -3.55, 0.92), (0.0, -2.75, 1.05), (0.02, 0.9, 1.85), (0.04, 0.75, 1.92))

    elif shot_id == 2:
        # Over-the-shoulder wood-paneled French law office. Pip (smug) signs parchment beside brass justice scales.
        build_law_office_set()
        pip = build_pip_3d("Pip", location=(0.18, 0.16, 0.0), rotation_z=-0.12, scale=1.02, expression="smug", pose="signing")
        animate_pip_living(pip, f_start, f_end, mouth_env)
        setup_lighting(scene, "warm_day", hero_target=(0.0, -0.35, 1.15))
        cam, aim = create_camera((-1.18, -2.75, 1.56), (0.05, -0.15, 1.18), lens_mm=34.0, fstop=3.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-1.18, -2.75, 1.56), (-0.78, -2.35, 1.48), (0.05, -0.15, 1.18), (0.12, -0.15, 1.24), orbit_deg=10.0)

    elif shot_id == 3:
        # Tight 3D close-up gliding from green franc bills to glowing miniature 3D apartment; Pip laughs behind.
        build_money_and_mini_apt_set()
        pip = build_pip_3d("Pip", location=(-0.05, 0.85, 0.0), rotation_z=0.0, scale=1.08, expression="laughing", pose="laughing")
        animate_pip_living(pip, f_start, f_end, mouth_env, excited=True)
        setup_lighting(scene, "warm_day", hero_target=(0.05, -0.45, 1.3))
        cam, aim = create_camera((-0.62, -3.15, 1.56), (-0.18, -0.48, 1.18), lens_mm=30.0, fstop=3.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.62, -3.15, 1.56), (0.58, -3.05, 1.62), (-0.18, -0.48, 1.18), (0.28, -0.35, 1.32))

    elif shot_id == 4:
        # Dynamic upward 3D crane tracking towering multi-tier cake with 95, 100, 110; Pip panics below!
        build_towering_cake_set()
        pip = build_pip_3d("Pip", location=(-0.98, -0.38, 0.0), rotation_z=-0.26, scale=0.88, expression="panicked", pose="panicking", sweat=True)
        animate_pip_living(pip, f_start, f_end, mouth_env, excited=True)
        setup_lighting(scene, "warm_sunset", hero_target=(0.1, 0.1, 2.2))
        cam, aim = create_camera((-0.45, -4.25, 1.15), (-0.12, 0.15, 1.50), lens_mm=28.0, fstop=4.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.45, -4.25, 1.15), (-0.30, -4.45, 2.75), (-0.12, 0.15, 1.50), (0.05, 0.2, 3.15))

    elif shot_id == 5:
        # Warm sunset French cafe: Jeanne enjoys chocolate & espresso left; camera arcs right to Pip buried in checks!
        build_sunset_cafe_set()
        build_jeanne_3d("Jeanne", location=(-1.15, 0.24, 0.0), rotation_z=0.14, scale=0.98, pose="cafe_chocolate")
        pip = build_pip_3d("Pip", location=(1.15, -0.25, 0.0), rotation_z=0.16, scale=1.0, expression="panicked", pose="buried_checks", sweat=True)
        animate_pip_living(pip, f_start, f_end, mouth_env, excited=True)
        setup_lighting(scene, "warm_sunset", hero_target=(0.0, 0.0, 1.1))
        cam, aim = create_camera((-1.15, -4.35, 1.62), (-0.55, 0.05, 1.02), lens_mm=26.0, fstop=3.6, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-1.15, -4.35, 1.62), (1.08, -4.15, 1.68), (-0.55, 0.05, 1.02), (0.78, -0.15, 1.02))

    elif shot_id == 6:
        # Moody dim office: giant glowing red 3D bar graph rockets through ceiling while Pip stares at smoking calculator.
        build_rising_chart_office_set()
        pip = build_pip_3d("Pip", location=(-0.92, 0.12, 0.0), rotation_z=-0.38, scale=0.98, expression="confused", pose="staring_calc", sweat=True)
        animate_pip_living(pip, f_start, f_end, mouth_env)
        setup_lighting(scene, "moody_dim", hero_target=(0.1, 0.3, 1.55))
        cam, aim = create_camera((-0.92, -3.75, 1.42), (0.05, 0.45, 1.55), lens_mm=28.0, fstop=3.8, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.92, -3.75, 1.42), (-0.30, -3.45, 1.55), (0.05, 0.45, 1.55), (0.28, 0.65, 2.05))

    elif shot_id == 7:
        # DEEP NIGHT-BLUE SHIFT + GOLDEN SPOTLIGHT: gleaming 3D gold pedestal & '122 YEARS' trophy, Pip wide-eyed!
        build_night_trophy_set()
        pip = build_pip_3d("Pip", location=(-0.98, 0.18, 0.0), rotation_z=-0.42, scale=0.92, expression="wide_eyed", pose="wide_eyed")
        animate_pip_living(pip, f_start, f_end, mouth_env)
        setup_lighting(scene, "night_blue", hero_target=(0.0, 0.0, 1.45))
        cam, aim = create_camera((-0.38, -4.05, 1.38), (-0.12, 0.0, 1.48), lens_mm=30.0, fstop=3.2, dof=True)
        animate_camera_move(cam, aim, f_start, f_end, (-0.38, -4.05, 1.38), (0.45, -3.35, 1.52), (-0.12, 0.0, 1.48), (0.0, 0.0, 1.52), orbit_deg=14.0)

    elif shot_id == 8:
        # Dramatic night-blue courtroom: massive shiny mahogany 3D gavel slams down onto glowing contract with sparks & shake,
        # then glides smoothly onto Pip's deadpan smirk!
        court = build_night_courtroom_gavel_set()
        pip = build_pip_3d("Pip", location=(0.68, 0.42, 0.0), rotation_z=0.18, scale=1.02, expression="deadpan", pose="smirk")
        animate_pip_living(pip, f_start, f_end, mouth_env)

        gavel_pivot = court["gavel_pivot"]
        gf = max(f_start + 6, min(f_end - 18, int(meta.get("gavelFrame", f_start + 18))))
        # Gavel windup -> rapid slam -> tiny bounce -> rest
        gavel_keys = [
            (f_start, 0.85),
            (max(f_start + 1, gf - 5), 1.05),
            (gf, 0.0),
            (gf + 2, 0.14),
            (gf + 5, 0.0),
            (f_end, 0.0),
        ]
        for fk, rot_y in gavel_keys:
            gavel_pivot.rotation_euler = (0.0, -rot_y, 0.0)
            gavel_pivot.keyframe_insert("rotation_euler", frame=fk)

        # Spark burst expanding at impact frame gf
        for sp, ang in court["sparks"]:
            sp.scale = (0.01, 0.01, 0.01)
            sp.location = (math.cos(ang) * 0.12, math.sin(ang) * 0.12, 0.04)
            sp.keyframe_insert("scale", frame=max(f_start, gf - 1))
            sp.keyframe_insert("location", frame=max(f_start, gf - 1))

            sp.scale = (1.35, 1.35, 1.35)
            sp.location = (math.cos(ang) * 0.42, math.sin(ang) * 0.42, 0.28)
            sp.keyframe_insert("scale", frame=gf + 2)
            sp.keyframe_insert("location", frame=gf + 2)

            sp.scale = (0.01, 0.01, 0.01)
            sp.location = (math.cos(ang) * 0.72, math.sin(ang) * 0.72, 0.08)
            sp.keyframe_insert("scale", frame=min(f_end, gf + 12))
            sp.keyframe_insert("location", frame=min(f_end, gf + 12))

        setup_lighting(scene, "night_blue", hero_target=(0.0, -0.25, 1.2))
        cam, aim = create_camera((-1.15, -3.15, 1.72), (-0.12, -0.45, 1.15), lens_mm=30.0, fstop=3.4, dof=True)
        animate_camera_move(
            cam, aim, f_start, f_end,
            (-1.15, -3.15, 1.72), (0.35, -2.85, 1.54),
            (-0.12, -0.45, 1.15), (0.55, 0.30, 1.30),
            shake_at_frame=gf, shake_amp=0.11,
        )


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--meta", required=True)
    p.add_argument("--shot", type=int, required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--still-frame", type=int, default=0)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--engine", default="BLENDER_EEVEE")
    p.add_argument("--step", type=int, default=1)
    return p.parse_args(argv)


def main():
    args = parse_args()
    meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    shot_info = next(s for s in meta["shots"] if s["shot"] == args.shot)
    f_start = int(shot_info["startFrame"])
    f_end = int(shot_info["endFrame"])

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    build_shot(args.shot, f_start, f_end, meta)
    configure_render(bpy.context.scene, width=args.width, height=args.height, samples=args.samples, engine=args.engine)

    scene = bpy.context.scene
    if args.still_frame > 0:
        sf = max(f_start, min(f_end, args.still_frame))
        scene.frame_set(sf)
        out_path = out_dir / f"shot_{args.shot:02d}_still.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[BLENDER] Shot {args.shot} still (f{sf}) -> {out_path}")
    else:
        import shutil
        step = max(1, int(args.step))
        scene.frame_start = f_start
        scene.frame_end = f_end
        scene.frame_step = step
        scene.render.filepath = str(out_dir / "frame_")
        bpy.ops.render.render(animation=True)
        if step > 1:
            last_src = None
            for f in range(f_start, f_end + 1):
                fp = out_dir / f"frame_{f:04d}.png"
                if fp.exists():
                    last_src = fp
                elif last_src is not None:
                    shutil.copy2(last_src, fp)
        print(f"[BLENDER] Shot {args.shot} animation (f{f_start}..f{f_end}, step={step}) -> {out_dir}")


if __name__ == "__main__":
    main()
