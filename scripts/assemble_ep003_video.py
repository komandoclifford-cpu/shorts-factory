#!/usr/bin/env python3
"""
Assemble exact-frame-count, silky-smooth sub-pixel 30fps 1080x1920 EP003_FINAL.mp4
from oversampled 864x1536 Cycles+OIDN+AgX plates + Cycles-lit Pip lip-sync/blink variants.
Streams raw RGB24 frames directly to ffmpeg stdin (zero ghosting, zero integer jitter,
exact 1420-frame sync with ASS 6-frame spring-pop callouts, captions, and -14 LUFS mix).
"""

import json
import math
import subprocess
import time
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_W, OUT_H = 1080, 1920
FPS = 30

PIP_SHOTS = {
    "s01a_hook_space",
    "s01b_hook_mistake",
    "s02a_launchpad",
    "s07_mission_control",
    "s09_pip_confused",
    "s12_desk_newtons",
}


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_whip_in(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 4


def camera_params(sname: str, idx: int, n_frames: int) -> tuple[float, float, float]:
    """
    Returns (zoom, cx_norm, cy_norm) in normalized [0..1] source plate coordinates.
    cx_norm/cy_norm = center of the crop window.
    Always clamped inside [0.5/zoom, 1.0 - 0.5/zoom] so zero black edges ever appear.
    """
    t = idx / float(max(1, n_frames - 1))
    u = ease_in_out(t)

    z = 1.0 + 0.12 * u
    cx, cy = 0.50, 0.50

    if sname == "s01a_hook_space":
        z = 1.00 + 0.13 * u
        cx = 0.49 + 0.02 * u
        cy = 0.50 - 0.01 * u
    elif sname == "s01b_hook_mistake":
        z = 1.02 + 0.13 * u
        cx = 0.48 + 0.03 * u
        cy = 0.50
    elif sname == "s02a_launchpad":
        z = 1.02 + 0.11 * u
        cy = 0.52 - 0.04 * u  # subtle upward tilt tracking rocket
    elif sname == "s02b_sky_track":
        z = 1.03 + 0.12 * u
        cx = 0.48 + 0.03 * u
        cy = 0.52 - 0.04 * u
    elif sname == "s03_solar_unfold":
        z = 1.06 + 0.05 * u
        cx = 0.48 + 0.04 * u  # gentle orbital drift right
    elif sname == "s04_inspection":
        z = 1.07 + 0.06 * u
        cx = 0.47 + 0.06 * u  # inspection sweep left -> right
    elif sname == "s05_mars_shadow":
        z = 1.00 + 0.14 * u  # ominous slow push-in
    elif sname == "s06a_orbit_beam":
        z = 1.04 + 0.07 * u
        cx = 0.48 + 0.04 * u
    elif sname == "s06b_signal_flatline":
        z = 1.03 + 0.10 * u
        if idx < 9:
            decay = math.exp(-idx * 0.42)
            sgn = 1.0 if idx % 2 == 0 else -1.0
            cx += sgn * 0.016 * decay
            cy += sgn * 0.010 * decay
    elif sname == "s07_mission_control":
        z = 1.00 + 0.12 * u
        cx = 0.49 + 0.02 * u
    elif sname == "s08_plunge_holo":
        z = 1.01 + 0.15 * u
        cy = 0.48 + 0.03 * u  # swoop downward toward burn impact
    elif sname == "s09_pip_confused":
        z = 1.00 + 0.14 * u
        cy = 0.50 - 0.01 * u
    elif sname == "s10_night_rulers":
        z = 1.05 + 0.08 * u
        cx = 0.475 + 0.05 * u  # smooth detective orbital glide across rulers
    elif sname == "s11_desk_pounds":
        z = 1.00 + 0.12 * u
        cx = 0.49 + 0.025 * u
    elif sname == "s12_desk_newtons":
        # Fast intentional whip-pan arrival over first 10 frames!
        if idx < 11:
            w = ease_whip_in(idx / 10.0)
            z = 1.08
            cx = 0.538 - 0.038 * w
        else:
            u2 = ease_in_out((idx - 11) / float(max(1, n_frames - 12)))
            z = 1.04 + 0.08 * u2
            cx = 0.50 - 0.01 * u2
    elif sname == "s13a_thruster_overfire":
        z = 1.03 + 0.12 * u
        if idx < 9:
            decay = math.exp(-idx * 0.45)
            sgn = 1.0 if idx % 2 == 0 else -1.0
            cx += sgn * 0.014 * decay
            cy += sgn * 0.012 * decay
    elif sname == "s13b_loop_zoom_mars":
        # Rapid accelerating zoom straight into bright fiery orange Mars glow -> seamless loop to S01A!
        acc = t ** 2.2
        z = 1.00 + 0.42 * acc
        cy = 0.50 + 0.04 * acc

    # Clamp center strictly inside valid crop bounds (zero black border!)
    half = 0.5 / z
    cx = max(half, min(1.0 - half, cx))
    cy = max(half, min(1.0 - half, cy))
    return z, cx, cy


def transform_subpixel(img: Image.Image, zoom: float, cx: float, cy: float) -> Image.Image:
    """Floating-point sub-pixel AFFINE bicubic crop/scale from source plate to exact 1080x1920."""
    sw, sh = img.size
    crop_w = sw / zoom
    crop_h = sh / zoom
    x0 = cx * sw - crop_w * 0.5
    y0 = cy * sh - crop_h * 0.5
    sx = crop_w / float(OUT_W)
    sy = crop_h / float(OUT_H)
    return img.transform(
        (OUT_W, OUT_H),
        Image.Transform.AFFINE,
        (sx, 0.0, x0, 0.0, sy, y0),
        resample=Image.Resampling.BICUBIC,
    )


def main():
    t0 = time.time()
    ep_dir = REPO_ROOT / "episodes" / "EP003"
    meta = json.loads((ep_dir / "meta_3d.json").read_text(encoding="utf-8"))
    plates_dir = ep_dir / "plates_3d"
    ass_path = Path(meta["assFile"])
    mix_wav = Path(meta["mixWav"])
    out_mp4 = ep_dir / "EP003_FINAL.mp4"
    mouth_env = meta.get("mouthEnvelope", [])
    total_frames = int(meta["totalFrames"])

    err_log = Path("/tmp/ffmpeg_ep003_asm.log")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(mix_wav),
        "-vf", f"ass={ass_path}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    err_fp = open(err_log, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err_fp)
    assert proc.stdin is not None

    written = 0
    for s in meta["shots"]:
        sid = int(s["shot"])
        sname = s["name"]
        f0, f1 = int(s["startFrame"]), int(s["endFrame"])
        n_frames = f1 - f0 + 1

        if sname in PIP_SHOTS:
            variants = {
                k: Image.open(plates_dir / f"shot_{sid:02d}_{k}.png").convert("RGB")
                for k in ("m0", "m2", "m3", "blink")
            }
        else:
            variants = {"base": Image.open(plates_dir / f"shot_{sid:02d}_base.png").convert("RGB")}

        for i in range(n_frames):
            g_frame = f0 + i
            if sname in PIP_SHOTS:
                mod = (i + 18) % 58
                if 0 <= mod <= 2:
                    src = variants["blink"]
                else:
                    amp = mouth_env[g_frame - 1] if 0 <= (g_frame - 1) < len(mouth_env) else 0.0
                    if amp < 0.22:
                        src = variants["m0"]
                    elif amp < 0.56:
                        src = variants["m2"]
                    else:
                        src = variants["m3"]
            else:
                src = variants["base"]

            z, cx, cy = camera_params(sname, i, n_frames)
            frame_img = transform_subpixel(src, z, cx, cy)
            proc.stdin.write(frame_img.tobytes())
            written += 1

        print(f"[ASM] Shot {sid:02d} ({sname}): wrote {n_frames}f (total {written}/{total_frames})", flush=True)

    proc.stdin.close()
    rc = proc.wait()
    err_fp.close()
    stderr_out = err_log.read_text(encoding="utf-8", errors="replace") if err_log.exists() else ""
    if rc != 0:
        raise RuntimeError(f"ffmpeg assembly failed (exit {rc}):\n{stderr_out[-1500:]}")
    err_log.unlink(missing_ok=True)

    print(f"[DONE] Assembled {written} frames -> {out_mp4} in {time.time() - t0:.1f}s", flush=True)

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


if __name__ == "__main__":
    main()
