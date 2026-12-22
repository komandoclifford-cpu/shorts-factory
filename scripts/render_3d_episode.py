#!/usr/bin/env python3
"""
One-Command Headless True-3D / 2.5D Shorts Renderer (Blender 4.0 Cycles + OIDN + AgX + FFmpeg Lanczos + ASS Callouts/Captions).

Usage:
  python3 scripts/render_3d_episode.py --episode episodes/EP003 --audio-only
  python3 scripts/render_3d_episode.py --episode episodes/EP003 --qa-only --engine CYCLES --width 720 --height 1280 --samples 32 --workers 2 --threads 2
  python3 scripts/render_3d_episode.py --episode episodes/EP003 --full --engine CYCLES --width 720 --height 1280 --samples 32 --workers 2 --threads 2 --step 1
"""

import argparse
import concurrent.futures
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))


def _blender_bin() -> str:
    local = Path("/home/antigravity/.local/blender-4.2.5/blender")
    if local.exists():
        return str(local)
    return "blender"


def _renderer_script_for_episode(ep_id: str) -> Path:
    if ep_id == "EP003":
        return REPO_ROOT / "blender_engine" / "render_ep003.py"
    return REPO_ROOT / "blender_engine" / "render_ep002.py"


def run_blender_shot(
    shot_id: int,
    ep_id: str,
    meta_path: Path,
    out_dir: Path,
    width: int,
    height: int,
    samples: int,
    engine: str,
    still_frame: int = 0,
    step: int = 1,
    threads: int = 0,
    keyframes_dir: Path | None = None,
) -> float:
    t0 = time.time()
    renderer = _renderer_script_for_episode(ep_id)
    cmd = []
    if engine == "BLENDER_EEVEE":
        cmd.extend(["xvfb-run", "-a"])
    cmd.extend([
        _blender_bin(), "-b", "--python-exit-code", "1",
        "--python", str(renderer),
        "--",
        "--meta", str(meta_path),
        "--shot", str(shot_id),
        "--out-dir", str(out_dir),
        "--width", str(width),
        "--height", str(height),
        "--samples", str(samples),
        "--engine", engine,
        "--step", str(step),
    ])
    if ep_id == "EP003" and threads > 0:
        cmd.extend(["--threads", str(threads)])
    if keyframes_dir is not None:
        cmd.extend(["--keyframes-dir", str(keyframes_dir)])
    if still_frame > 0:
        cmd.extend(["--still-frame", str(still_frame)])

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0:
        tail = "\n".join(proc.stdout.splitlines()[-35:])
        raise RuntimeError(f"Blender shot {shot_id} failed (exit {proc.returncode}):\n{tail}")
    elapsed = time.time() - t0
    print(f"[RENDER] Shot {shot_id:02d} completed in {elapsed:.1f}s", flush=True)
    return elapsed


def render_qa_contact_sheet(
    ep_dir: Path,
    meta: dict,
    width: int,
    height: int,
    samples: int,
    engine: str,
    workers: int = 2,
    threads: int = 2,
):
    """Render 1 hero still per shot (with actual burned ASS callouts + captions) -> contact sheet grid."""
    ep_id = meta["episodeId"]
    qa_dir = ep_dir / "qa_frames_3d"
    tex_cache = qa_dir / "tex_cache"
    if qa_dir.exists():
        for child in qa_dir.iterdir():
            if child.name == "tex_cache":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink(missing_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)
    tex_cache.mkdir(parents=True, exist_ok=True)

    meta_path = ep_dir / "meta_3d.json"
    ass_path = Path(meta["assFile"])

    tasks = []
    for s in meta["shots"]:
        sid = s["shot"]
        sname = s["name"]
        sf = int(s["startFrame"] + (s["endFrame"] - s["startFrame"]) * 0.52)
        if ep_id == "EP002" and sid == 8:
            sf = int(meta.get("gavelFrame", sf))
        elif sname == "s04_inspection":
            sf = int(s["startFrame"] + (s["endFrame"] - s["startFrame"]) * 0.78)
        elif sname == "s01a_hook_space":
            sf = int(s["startFrame"] + (s["endFrame"] - s["startFrame"]) * 0.45)
        elif sname == "s13b_loop_zoom_mars":
            sf = int(s["startFrame"] + (s["endFrame"] - s["startFrame"]) * 0.75)
        tasks.append((sid, sf, s["startTime"], s["endTime"], sname))

    n_shots = len(tasks)
    print(f"[QA] Rendering {n_shots} preview stills ({width}x{height}, {samples} samples, {engine}, {workers} workers x {threads} threads)...", flush=True)
    t_qa = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [
            pool.submit(run_blender_shot, sid, ep_id, meta_path, qa_dir, width, height, samples, engine, sf, 1, threads)
            for sid, sf, _, _, _ in tasks
        ]
        for f in futs:
            f.result()

    cols = 4
    rows = int(math.ceil(n_shots / float(cols)))
    tile_w, tile_h = (270, 480) if rows >= 5 else ((324, 576) if rows >= 4 else (360, 640))
    sheet = Image.new("RGB", (tile_w * cols + (cols + 1) * 6, tile_h * rows + (rows + 1) * 6), (12, 14, 20))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except Exception:
        font = ImageFont.load_default()

    for idx, (sid, sf, st, et, sname) in enumerate(tasks):
        raw_png = qa_dir / f"shot_{sid:02d}_still.png"
        cap_png = qa_dir / f"shot_{sid:02d}_cap.png"
        t_sec = (sf - 1) / float(meta["fps"])
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", "0.1", "-i", str(raw_png),
            "-vf", f"scale=1080:1920:flags=lanczos,setpts=PTS+{t_sec:.3f}/TB,ass={ass_path},scale={tile_w}:{tile_h}:flags=lanczos",
            "-frames:v", "1",
            str(cap_png),
        ]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        img = Image.open(cap_png if cap_png.exists() and r.returncode == 0 else raw_png).convert("RGB").resize((tile_w, tile_h))
        col = idx % cols
        row = idx // cols
        ox = col * (tile_w + 6) + 6
        oy = row * (tile_h + 6) + 6
        sheet.paste(img, (ox, oy))
        draw.rectangle([ox + 6, oy + 6, ox + tile_w - 6, oy + 32], fill=(10, 12, 18))
        draw.text((ox + 12, oy + 10), f"S{sid:02d}: {sname} ({et-st:.1f}s)", fill=(255, 212, 59), font=font)

    out_sheet = ep_dir / "qa_contact_sheet_3d.png"
    sheet.save(out_sheet)
    print(f"[QA] Saved {rows}x{cols} contact sheet -> {out_sheet} in {time.time() - t_qa:.1f}s", flush=True)


def render_full_video(
    ep_dir: Path,
    meta: dict,
    width: int,
    height: int,
    samples: int,
    engine: str,
    workers: int,
    step: int = 1,
    threads: int = 2,
):
    ep_id = meta["episodeId"]
    t_all = time.time()
    frames_dir = ep_dir / "tmp_3d_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    meta_path = ep_dir / "meta_3d.json"
    out_name = f"{ep_id}_FINAL.mp4" if ep_id == "EP003" else f"{ep_id}_3D_FINAL.mp4"
    out_mp4 = ep_dir / out_name
    ass_path = Path(meta["assFile"])
    mix_wav = Path(meta["mixWav"])
    fps = int(meta["fps"])

    # Per-shot Cycles keyframe + independent minterpolate 30fps pipeline (zero cross-cut smearing!)
    if ep_id == "EP003" and step > 1:
        clips_dir = frames_dir / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)
        total_kfs = 0
        shot_clips: list[Path] = []
        n_shots = len(meta["shots"])
        print(
            f"[FULL-KF] Rendering {n_shots} shots with step={step} Cycles keyframes ({width}x{height}, {samples}s, {engine}, {workers}w x {threads}t) + per-shot minterpolate 30fps...",
            flush=True,
        )
        for s in meta["shots"]:
            sid = int(s["shot"])
            sname = s["name"]
            f0, f1 = int(s["startFrame"]), int(s["endFrame"])
            n_frames = f1 - f0 + 1
            kf_dir = frames_dir / f"kf_s{sid:02d}"
            run_blender_shot(
                sid, ep_id, meta_path, frames_dir, width, height, samples, engine, 0, step, threads, keyframes_dir=kf_dir
            )
            kfs = sorted(kf_dir.glob("kf_*.png"))
            n_kf = len(kfs)
            total_kfs += n_kf
            clip_path = clips_dir / f"shot_{sid:02d}.mkv"
            # Exact input framerate so keyframe 1 maps to frame 0 and keyframe N maps to frame (n_frames-1)
            in_fps = (max(1, n_kf - 1) * float(fps)) / float(max(1, n_frames - 1))
            t_mi = time.time()
            mi_filter = (
                f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=obmc:me_mode=bidir:me=ds:vsbmc=1,"
                f"tpad=stop_mode=clone:stop_duration=0.25,trim=start_frame=0:end_frame={n_frames},setpts=PTS-STARTPTS"
            )
            cmd_mi = [
                "ffmpeg", "-y",
                "-framerate", f"{in_fps:.6f}",
                "-start_number", "1",
                "-i", str(kf_dir / "kf_%04d.png"),
                "-vf", mi_filter,
                "-r", str(fps),
                "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p",
                "-an", str(clip_path),
            ]
            pr = subprocess.run(cmd_mi, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if pr.returncode != 0:
                raise RuntimeError(f"minterpolate failed on shot {sid} ({sname}):\n{pr.stderr[-1200:]}")
            print(f"[INTERP] Shot {sid:02d} ({sname}): {n_kf} kfs -> {n_frames}f @ 30fps in {time.time() - t_mi:.1f}s", flush=True)
            shot_clips.append(clip_path)
            shutil.rmtree(kf_dir, ignore_errors=True)

        concat_txt = clips_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{cp.resolve()}'" for cp in shot_clips) + "\n", encoding="utf-8")

        vf = f"scale=1080:1920:flags=lanczos,ass={ass_path}"
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(mix_wav),
            "-vf", vf,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ]
        print(f"[MUX] Concatenating {len(shot_clips)} clips ({total_kfs} Cycles kfs), upscaling to 1080x1920 & burning callouts/captions -> {out_mp4}", flush=True)
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg concat/mux failed:\n{proc.stderr[-1500:]}")
    else:
        n_shots = len(meta["shots"])
        print(
            f"[FULL] Rendering {n_shots} shots ({meta['totalFrames']} frames total, step={step}) "
            f"at {width}x{height} ({samples} samples, {engine}, {workers} workers x {threads} threads)...",
            flush=True,
        )
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [
                pool.submit(
                    run_blender_shot, s["shot"], ep_id, meta_path, frames_dir, width, height, samples, engine, 0, step, threads
                )
                for s in meta["shots"]
            ]
            for f in futs:
                f.result()

        rendered = sorted(frames_dir.glob("frame_*.png"))
        print(f"[FULL] Ready {len(rendered)} PNG frames (expected {meta['totalFrames']})", flush=True)

        vf = f"scale=1080:1920:flags=lanczos,ass={ass_path}"
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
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
        print(f"[MUX] Upscaling to 1080x1920 & burning callouts/captions -> {out_mp4}", flush=True)
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg mux failed:\n{proc.stderr[-1500:]}")

    shutil.rmtree(frames_dir, ignore_errors=True)

    total_time = time.time() - t_all
    print(f"[DONE] {out_mp4} rendered in {total_time:.1f}s ({total_time/60:.2f} min)", flush=True)

    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels",
            "-of", "default=noprint_wrappers=1",
            str(out_mp4),
        ],
        stdout=subprocess.PIPE, text=True,
    )
    print("[FFPROBE]\n" + probe.stdout.strip(), flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--episode", required=True)
    p.add_argument("--audio-only", action="store_true")
    p.add_argument("--reuse-voice", action="store_true")
    p.add_argument("--qa-only", action="store_true")
    p.add_argument("--full", action="store_true")
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--height", type=int, default=1280)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--threads", type=int, default=2)
    args = p.parse_args()

    ep_dir = Path(args.episode).resolve()
    ep_id = ep_dir.name
    from blender_engine.audio_and_captions import build_ep002_audio_and_captions, build_ep003_audio_and_captions

    meta_path = ep_dir / "meta_3d.json"
    if args.audio_only or not meta_path.exists():
        if ep_id == "EP003":
            meta = build_ep003_audio_and_captions(ep_dir, reuse_voice=args.reuse_voice)
        else:
            meta = build_ep002_audio_and_captions(ep_dir, reuse_voice=args.reuse_voice)
    else:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    if args.audio_only:
        return
    if args.qa_only:
        render_qa_contact_sheet(ep_dir, meta, args.width, args.height, args.samples, args.engine, args.workers, args.threads)
    if args.full:
        render_full_video(ep_dir, meta, args.width, args.height, args.samples, args.engine, args.workers, args.step, args.threads)


if __name__ == "__main__":
    main()
