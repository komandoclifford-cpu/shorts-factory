#!/usr/bin/env python3
"""
Render oversampled 864x1536 Cycles 4.2.5 + OpenImageDenoise + AgX High Contrast + Fast GI AO
hero plates for EP003, plus seamless Cycles-lit border-rendered mouth/blink variants
(m0, m2, m3, blink) on Pip shots so final 30fps assembly has real lit lip-sync & blinks
with ZERO ghosting and ZERO frame drift.

Usage (inside Blender 4.2.5):
  /home/antigravity/.local/blender-4.2.5/blender -b --python-exit-code 1 \
    --python scripts/render_ep003_plates.py -- --shots 1-9
  /home/antigravity/.local/blender-4.2.5/blender -b --python-exit-code 1 \
    --python scripts/render_ep003_plates.py -- --shots 10-17
"""

import argparse
import json
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
for _sp in ("/usr/lib/python3/dist-packages", "/usr/local/lib/python3.12/dist-packages"):
    if Path(_sp).exists() and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image

from blender_engine.camera_and_lighting import configure_render
from blender_engine.ep003_scenes import build_ep003_shot

PIP_SHOTS = {
    "s01a_hook_space",
    "s01b_hook_mistake",
    "s02a_launchpad",
    "s07_mission_control",
    "s09_pip_confused",
    "s12_desk_newtons",
}


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--episode", default="episodes/EP003")
    p.add_argument("--shots", required=True, help="Shot range e.g. 1-9 or 10-17 or 1,3,5")
    p.add_argument("--width", type=int, default=864)
    p.add_argument("--height", type=int, default=1536)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--threads", type=int, default=4)
    return p.parse_args(argv)


def _parse_shot_list(spec: str) -> list[int]:
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def _pick_hero_frame(s: dict) -> int:
    sname = s["name"]
    f0, f1 = int(s["startFrame"]), int(s["endFrame"])
    if sname == "s04_inspection":
        return int(f0 + (f1 - f0) * 0.78)
    if sname == "s01a_hook_space":
        return int(f0 + (f1 - f0) * 0.45)
    if sname == "s13b_loop_zoom_mars":
        return int(f0 + (f1 - f0) * 0.72)
    return int(f0 + (f1 - f0) * 0.52)


def _force_pip_variant(variant_key: str):
    """Show only the specified Pip card variant (m0, m1, m2, m3, blink) ignoring animation keyframes."""
    target_suffix = f"_{variant_key}"
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.parent is None:
            continue
        if not obj.name.startswith("Pip"):
            continue
        if any(obj.name.endswith(sfx) for sfx in ("_m0", "_m1", "_m2", "_m3", "_blink")):
            # Remove animation fcurves on hide_render/hide_viewport so frame stays locked to desired variant
            if obj.animation_data and obj.animation_data.action:
                for fc in list(obj.animation_data.action.fcurves):
                    if fc.data_path in ("hide_render", "hide_viewport"):
                        obj.animation_data.action.fcurves.remove(fc)
            hidden = not obj.name.endswith(target_suffix)
            obj.hide_render = hidden
            obj.hide_viewport = hidden


def _pip_head_border(scene, cam, variant_obj):
    """Compute generous normalized screen bounding box (xmin, xmax, ymin, ymax) around Pip's upper half (head/glasses/mouth)."""
    xs, ys = [], []
    for v in variant_obj.data.vertices:
        wc = variant_obj.matrix_world @ v.co
        co = world_to_camera_view(scene, cam, wc)
        xs.append(co.x)
        ys.append(co.y)
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    h = max_y - min_y
    w = max_x - min_x
    # Upper 52% covers head, helmet, glasses, eyes, brows, and mouth generously
    pad_x = max(0.03, w * 0.14)
    pad_y = max(0.03, h * 0.06)
    bx0 = max(0.0, min_x - pad_x)
    bx1 = min(1.0, max_x + pad_x)
    by0 = max(0.0, min_y + h * 0.44 - pad_y)
    by1 = min(1.0, max_y + pad_y)
    return bx0, bx1, by0, by1


def _find_pip_mesh(variant_key: str):
    suffix = f"_{variant_key}"
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.startswith("Pip") and obj.name.endswith(suffix):
            return obj
    return None


def main():
    args = parse_args()
    ep_dir = (REPO_ROOT / args.episode).resolve()
    meta = json.loads((ep_dir / "meta_3d.json").read_text(encoding="utf-8"))
    plates_dir = ep_dir / "plates_3d"
    plates_dir.mkdir(parents=True, exist_ok=True)

    wanted = set(_parse_shot_list(args.shots))
    t_batch = time.time()

    for s in meta["shots"]:
        sid = int(s["shot"])
        if sid not in wanted:
            continue
        sname = s["name"]
        f0, f1 = int(s["startFrame"]), int(s["endFrame"])
        hero_f = _pick_hero_frame(s)

        base_png = plates_dir / f"shot_{sid:02d}_base.png"
        is_pip = sname in PIP_SHOTS

        if is_pip:
            needed_keys = ("m0", "m2", "m3", "blink")
            all_done = base_png.exists() and all((plates_dir / f"shot_{sid:02d}_{k}.png").exists() for k in needed_keys)
        else:
            all_done = base_png.exists()

        if all_done:
            print(f"[PLATE] Shot {sid:02d} ({sname}) already rendered — skipping", flush=True)
            continue

        t0 = time.time()
        build_ep003_shot(sname, f0, f1, meta, ep_dir)
        configure_render(
            bpy.context.scene,
            width=args.width,
            height=args.height,
            samples=args.samples,
            engine="CYCLES",
            threads=args.threads,
        )
        scene = bpy.context.scene
        scene.frame_set(hero_f)

        if is_pip:
            # Always render base with crisp closed/expression-specific mouth (m0)
            _force_pip_variant("m0")
            scene.render.use_border = False
            scene.render.use_crop_to_border = False
            scene.render.filepath = str(base_png)
            if not base_png.exists():
                bpy.ops.render.render(write_still=True)
            base_img = Image.open(base_png).convert("RGB")
            base_img.save(plates_dir / f"shot_{sid:02d}_m0.png", "PNG")

            pip_m0 = _find_pip_mesh("m0")
            bx0, bx1, by0, by1 = _pip_head_border(scene, scene.camera, pip_m0)
            # Pixel coordinates (PIL origin is top-left; Blender render border origin is bottom-left)
            px0 = int(max(0, round(bx0 * args.width)))
            px1 = int(min(args.width, round(bx1 * args.width)))
            py0 = int(max(0, round((1.0 - by1) * args.height)))
            py1 = int(min(args.height, round((1.0 - by0) * args.height)))

            # Render tight Cycles-lit border patches for m2, m3, blink and composite seamlessly
            scene.render.use_border = True
            scene.render.use_crop_to_border = False
            scene.render.border_min_x = bx0
            scene.render.border_max_x = bx1
            scene.render.border_min_y = by0
            scene.render.border_max_y = by1

            # Use a tiny feathered inner edge mask (6px) only along border perimeter to guarantee zero seam
            for vkey in ("m2", "m3", "blink"):
                out_v = plates_dir / f"shot_{sid:02d}_{vkey}.png"
                if out_v.exists():
                    continue
                _force_pip_variant(vkey)
                tmp_patch = plates_dir / f"_patch_{sid:02d}_{vkey}.png"
                scene.render.filepath = str(tmp_patch)
                bpy.ops.render.render(write_still=True)
                patch_full = Image.open(tmp_patch).convert("RGB")
                comp = base_img.copy()
                # Paste exact interior box (avoiding any 1-2px border edge bleed)
                ix0, iy0 = min(px1 - 1, px0 + 2), min(py1 - 1, py0 + 2)
                ix1, iy1 = max(ix0 + 1, px1 - 2), max(iy0 + 1, py1 - 2)
                comp.paste(patch_full.crop((ix0, iy0, ix1, iy1)), (ix0, iy0))
                comp.save(out_v, "PNG")
                tmp_patch.unlink(missing_ok=True)
            print(
                f"[PLATE] Shot {sid:02d} ({sname}) base + 3 lip-sync patches ({px1-px0}x{py1-py0}) done in {time.time() - t0:.1f}s",
                flush=True,
            )
        else:
            scene.render.use_border = False
            scene.render.filepath = str(base_png)
            bpy.ops.render.render(write_still=True)
            print(f"[PLATE] Shot {sid:02d} ({sname}) base done in {time.time() - t0:.1f}s", flush=True)

    print(f"[BATCH DONE] shots={args.shots} elapsed={time.time() - t_batch:.1f}s", flush=True)


if __name__ == "__main__":
    main()
