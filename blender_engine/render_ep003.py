"""
Blender 4.2.5 Cycles Shot Renderer for EP003 ("NASA's $125M Math Mistake").
Supports:
- Single hero still (--still-frame N) for QA contact sheets
- Full 30fps animation (step=1)
- Per-shot Cycles keyframe mode (--step 15 --keyframes-dir ...) saving sequential
  kf_0001.png .. kf_NNNN.png ALWAYS including both f_start and f_end so ffmpeg
  minterpolate smoothly interpolates each shot independently with zero cross-cut smearing.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
for _sp in ("/usr/lib/python3/dist-packages", "/usr/local/lib/python3.12/dist-packages"):
    if Path(_sp).exists() and _sp not in sys.path:
        sys.path.append(_sp)

from blender_engine.camera_and_lighting import configure_render
from blender_engine.ep003_scenes import build_ep003_shot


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
    p.add_argument("--keyframes-dir", default="")
    p.add_argument("--still-frame", type=int, default=0)
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--height", type=int, default=1280)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--step", type=int, default=15)
    p.add_argument("--threads", type=int, default=4)
    return p.parse_args(argv)


def main():
    args = parse_args()
    meta_path = Path(args.meta).resolve()
    ep_dir = meta_path.parent
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    shot_info = next(s for s in meta["shots"] if s["shot"] == args.shot)
    shot_name = shot_info["name"]
    f_start = int(shot_info["startFrame"])
    f_end = int(shot_info["endFrame"])

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    build_ep003_shot(shot_name, f_start, f_end, meta, ep_dir)
    configure_render(
        bpy.context.scene,
        width=args.width,
        height=args.height,
        samples=args.samples,
        engine=args.engine,
        threads=args.threads,
    )

    scene = bpy.context.scene
    if args.still_frame > 0:
        sf = max(f_start, min(f_end, args.still_frame))
        scene.frame_set(sf)
        out_path = out_dir / f"shot_{args.shot:02d}_still.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[BLENDER] Shot {args.shot:02d} still (f{sf}) -> {out_path}", flush=True)
    elif args.keyframes_dir:
        kf_dir = Path(args.keyframes_dir).resolve()
        kf_dir.mkdir(parents=True, exist_ok=True)
        step = max(1, int(args.step))
        frames = list(range(f_start, f_end + 1, step))
        if frames[-1] != f_end:
            frames.append(f_end)
        for idx, fr in enumerate(frames, start=1):
            scene.frame_set(fr)
            fp = kf_dir / f"kf_{idx:04d}.png"
            scene.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"[KF] Shot {args.shot:02d} ({shot_name}) {idx}/{len(frames)} f{fr} -> {fp.name}", flush=True)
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
        print(f"[BLENDER] Shot {args.shot:02d} animation (f{f_start}..f{f_end}, step={step}) -> {out_dir}", flush=True)


if __name__ == "__main__":
    main()
