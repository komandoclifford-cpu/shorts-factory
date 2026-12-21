#!/usr/bin/env python3
"""
One-Command Headless True-3D Shorts Renderer (Blender 4.0 + FFmpeg Lanczos + ASS Captions).

Usage:
  python3 scripts/render_3d_episode.py --episode episodes/EP002 --audio-only
  python3 scripts/render_3d_episode.py --episode episodes/EP002 --qa-only
  python3 scripts/render_3d_episode.py --episode episodes/EP002 --full [--width 540 --height 960 --samples 8 --workers 4]
"""

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))


def run_blender_shot(shot_id: int, meta_path: Path, out_dir: Path, width: int, height: int, samples: int, engine: str, still_frame: int = 0, step: int = 1) -> float:
    t0 = time.time()
    cmd = [
        "xvfb-run", "-a", "blender", "-b",
        "--python", str(REPO_ROOT / "blender_engine" / "render_ep002.py"),
        "--",
        "--meta", str(meta_path),
        "--shot", str(shot_id),
        "--out-dir", str(out_dir),
        "--width", str(width),
        "--height", str(height),
        "--samples", str(samples),
        "--engine", engine,
        "--step", str(step),
    ]
    if still_frame > 0:
        cmd.extend(["--still-frame", str(still_frame)])

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0:
        tail = "\n".join(proc.stdout.splitlines()[-30:])
        raise RuntimeError(f"Blender shot {shot_id} failed (exit {proc.returncode}):\n{tail}")
    elapsed = time.time() - t0
    print(f"[RENDER] Shot {shot_id} completed in {elapsed:.1f}s")
    return elapsed


def render_qa_contact_sheet(ep_dir: Path, meta: dict, width: int, height: int, samples: int, engine: str):
    """Render 1 hero still per shot (with caption preview burned via ffmpeg) -> 2x4 contact sheet."""
    qa_dir = ep_dir / "qa_frames_3d"
    if qa_dir.exists():
        shutil.rmtree(qa_dir)
    qa_dir.mkdir(parents=True, exist_ok=True)
    meta_path = ep_dir / "meta_3d.json"
    ass_path = Path(meta["assFile"])

    # Pick visually expressive still frames (e.g., Shot 8 right on gavel slam!)
    tasks = []
    for s in meta["shots"]:
        sid = s["shot"]
        sf = int(s["startFrame"] + (s["endFrame"] - s["startFrame"]) * 0.45)
        if sid == 8:
            sf = int(meta.get("gavelFrame", sf))
        elif sid == 4:
            sf = int(s["startFrame"] + (s["endFrame"] - s["startFrame"]) * 0.58)
        tasks.append((sid, sf, s["startTime"], s["endTime"], s["name"]))

    print(f"[QA] Rendering 8 true-3D preview stills ({width}x{height}, {samples} samples, {engine})...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futs = [
            pool.submit(run_blender_shot, sid, meta_path, qa_dir, width, height, samples, engine, sf, 1)
            for sid, sf, _, _, _ in tasks
        ]
        for f in futs:
            f.result()

    # Burn actual caption at that exact timestamp using ffmpeg onto each still, then stitch 2x4 grid
    tile_w, tile_h = 360, 640
    sheet = Image.new("RGB", (tile_w * 4 + 24, tile_h * 2 + 16), (12, 14, 20))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for idx, (sid, sf, st, et, sname) in enumerate(tasks):
        raw_png = qa_dir / f"shot_{sid:02d}_still.png"
        cap_png = qa_dir / f"shot_{sid:02d}_cap.png"
        t_sec = (sf - 1) / float(meta["fps"])
        # Burn ASS caption at exact timestamp by offsetting with copyts
        # Scale to 1080x1920 so ASS PlayRes matches 1:1, then shrink for grid
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", "0.1", "-i", str(raw_png),
            "-vf", f"scale=1080:1920:flags=lanczos,setpts=PTS+{t_sec:.3f}/TB,ass={ass_path},scale={tile_w}:{tile_h}:flags=lanczos",
            "-frames:v", "1",
            str(cap_png),
        ]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        img = Image.open(cap_png if cap_png.exists() and r.returncode == 0 else raw_png).convert("RGB").resize((tile_w, tile_h))
        col = idx % 4
        row = idx // 4
        ox = col * (tile_w + 6) + 3
        oy = row * (tile_h + 6) + 3
        sheet.paste(img, (ox, oy))
        draw.rectangle([ox + 8, oy + 8, ox + 178, oy + 36], fill=(10, 12, 18))
        draw.text((ox + 16, oy + 12), f"S{sid}: {sname}", fill=(255, 212, 59), font=font)

    out_sheet = ep_dir / "qa_contact_sheet_3d.png"
    sheet.save(out_sheet)
    print(f"[QA] Saved 2x4 contact sheet -> {out_sheet}")


def render_full_video(ep_dir: Path, meta: dict, width: int, height: int, samples: int, engine: str, workers: int, step: int = 2):
    t_all = time.time()
    frames_dir = ep_dir / "tmp_3d_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    meta_path = ep_dir / "meta_3d.json"

    print(f"[FULL] Rendering 8 shots ({meta['totalFrames']} frames total, step={step}) at {width}x{height} ({samples} samples, {engine}, {workers} workers)...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [
            pool.submit(run_blender_shot, s["shot"], meta_path, frames_dir, width, height, samples, engine, 0, step)
            for s in meta["shots"]
        ]
        for f in futs:
            f.result()

    # Check frame count
    rendered = sorted(frames_dir.glob("frame_*.png"))
    print(f"[FULL] Ready {len(rendered)} PNG frames (expected {meta['totalFrames']})")

    out_mp4 = ep_dir / f"{meta['episodeId']}_3D_FINAL.mp4"
    ass_path = Path(meta["assFile"])
    mix_wav = Path(meta["mixWav"])

    # Upscale sharply with Lanczos to 1080x1920, burn ASS captions, encode H.264 yuv420p + AAC 192k 48kHz
    vf = f"scale=1080:1920:flags=lanczos,ass={ass_path}"
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(meta["fps"]),
        "-start_number", "1",
        "-i", str(frames_dir / "frame_%04d.png"),
        "-i", str(mix_wav),
        "-vf", vf,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    print(f"[MUX] Encoding & burning captions -> {out_mp4}")
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed:\n{proc.stderr[-1500:]}")

    # Clean up temporary frame dump immediately
    shutil.rmtree(frames_dir, ignore_errors=True)

    total_time = time.time() - t_all
    print(f"[DONE] {out_mp4} rendered in {total_time:.1f}s ({total_time/60:.2f} min)")

    # Print ffprobe summary
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_name,width,height,r_frame_rate,sample_rate,channels",
            "-of", "default=noprint_wrappers=1",
            str(out_mp4),
        ],
        stdout=subprocess.PIPE, text=True,
    )
    print("[FFPROBE]\n" + probe.stdout.strip())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--episode", required=True)
    p.add_argument("--audio-only", action="store_true")
    p.add_argument("--reuse-voice", action="store_true")
    p.add_argument("--qa-only", action="store_true")
    p.add_argument("--full", action="store_true")
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    p.add_argument("--samples", type=int, default=2)
    p.add_argument("--step", type=int, default=2)
    p.add_argument("--engine", default="BLENDER_EEVEE")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()

    ep_dir = Path(args.episode).resolve()
    from blender_engine.audio_and_captions import build_ep002_audio_and_captions

    meta_path = ep_dir / "meta_3d.json"
    if args.audio_only or not meta_path.exists():
        meta = build_ep002_audio_and_captions(ep_dir, reuse_voice=args.reuse_voice)
    else:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    if args.audio_only:
        return
    if args.qa_only:
        render_qa_contact_sheet(ep_dir, meta, args.width, args.height, args.samples, args.engine)
    if args.full:
        render_full_video(ep_dir, meta, args.width, args.height, args.samples, args.engine, args.workers, args.step)


if __name__ == "__main__":
    main()
