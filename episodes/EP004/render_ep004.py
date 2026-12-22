#!/usr/bin/env python3
"""EP004 — Path B studio render (Poly Haven CC0 models + Cycles + Rhubarb + real CC0 SFX).

Orchestrator (system python):  python3 episodes/EP004/render_ep004.py assets|audio|qa|full
Blender worker (internal):     blender -b --python episodes/EP004/render_ep004.py -- shot N ...
"""
import json, math, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EP = ROOT / "episodes" / "EP004"
TMP = ROOT / "out" / "EP004"
FPS = 30
W0, H0 = 720, 1280
W1, H1 = 1080, 1920
sys.path.insert(0, str(ROOT))

MODELS = {  # id -> (target height m)
    "brass_pot_02": 0.32, "modern_ceiling_lamp_01": 0.7, "fire_hydrant": 0.9,
    "metal_office_desk": 0.95, "dining_chair_02": 0.95, "alarm_clock_01": 0.22,
    "wooden_bookshelf_worn": 2.1, "Lantern_01": 0.45,
}
HDRIS = ["kloofendal_48d_partly_cloudy_puresky", "qwantani_sunset_puresky", "qwantani_night_puresky"]
PARTS = ROOT / "assets_cache" / "pip_parts"
EXPR = {1: "shocked", 2: "neutral", 3: "shocked", 4: "shocked", 5: "smug", 6: "shocked", 7: "panicked",
        8: "shocked", 9: "smug", 10: "neutral", 11: "shocked", 12: "neutral", 13: "shocked",
        14: "panicked", 15: "panicked", 16: "smug"}
SUN = {"RULE": "#FFD43B"}


def load_ep():
    return json.loads((EP / "episode.json").read_text(encoding="utf-8"))


# =====================================================================
#                         ORCHESTRATOR SIDE
# =====================================================================
def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def step_assets():
    from blender_engine.assets_downloader import fetch_polyhaven_hdri, fetch_polyhaven_model
    ok, bad = [], []
    for m in MODELS:
        try:
            fetch_polyhaven_model(m, "1k"); ok.append(m)
        except Exception as e:  # network blip must never halt rendering
            bad.append(m); print("[assets] model fallback", m, e)
    for h in HDRIS:
        try:
            fetch_polyhaven_hdri(h, "1k")
        except Exception as e:
            print("[assets] HDRI fail", h, e)
    print("[assets] models ok:", ok, "fallback:", bad)
    (TMP).mkdir(parents=True, exist_ok=True)
    (TMP / "assets_status.json").write_text(json.dumps({"ok": ok, "fallback": bad}))
    make_uncle_png()


def make_uncle_png():
    from PIL import Image, ImageDraw
    out = ROOT / "assets_cache" / "uncle.png"
    if out.exists():
        return
    S = 2
    img = Image.new("RGBA", (360 * S, 560 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    INK = (11, 10, 12, 255)
    def e(b, f, w=7): d.ellipse([c * S for c in b], fill=f, outline=INK, width=w * S)
    def r(b, f, rad=18, w=7): d.rounded_rectangle([c * S for c in b], radius=rad * S, fill=f, outline=INK, width=w * S)
    COAT, STRIPE, SKIN, YEL = (52, 58, 92, 255), (240, 230, 90, 255), (240, 196, 160, 255), (252, 200, 30, 255)
    r((110, 400, 250, 548), (40, 44, 70, 255), 14)                    # legs
    r((100, 548, 160, 560), INK, 4); r((200, 548, 260, 560), INK, 4)
    r((70, 220, 290, 420), COAT)                                      # coat
    r((72, 330, 288, 352), STRIPE, 4); r((72, 372, 288, 394), STRIPE, 4)
    r((20, 230, 80, 400), COAT, 26); e((14, 380, 84, 440), SKIN)      # left arm down
    r((280, 110, 345, 300), COAT, 26); e((272, 70, 352, 140), SKIN)   # right arm raised, pointing
    e((100, 70, 260, 240), SKIN)                                      # head
    d.pieslice([c * S for c in (92, 20, 268, 200)], 180, 360, fill=YEL, outline=INK, width=7 * S)  # helmet dome
    r((84, 104, 276, 128), YEL, 8)                                    # brim
    r((158, 52, 202, 94), (220, 40, 40, 255), 8, 5)                   # shield
    e((130, 148, 178, 188), (255, 255, 255, 255), 5); e((184, 148, 232, 188), (255, 255, 255, 255), 5)
    e((148, 160, 166, 180), INK, 2); e((202, 160, 220, 180), INK, 2)
    d.polygon([(c[0] * S, c[1] * S) for c in [(118, 202), (180, 190), (242, 202), (228, 222), (180, 212), (132, 222)]],
              fill=(90, 56, 34, 255), outline=INK)                     # mustache
    img.resize((360, 560), Image.LANCZOS).save(out)


def tts_line(text, voice_cfg, out_mp3):
    import asyncio, edge_tts
    async def go():
        words = []
        try:
            com = edge_tts.Communicate(text, voice_cfg["voice"], rate=voice_cfg["rate"], pitch=voice_cfg["pitch"],
                                       boundary="WordBoundary")
        except TypeError:
            com = edge_tts.Communicate(text, voice_cfg["voice"], rate=voice_cfg["rate"], pitch=voice_cfg["pitch"])
        with open(out_mp3, "wb") as f:
            async for ch in com.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    words.append((ch["text"], ch["offset"] / 1e7, ch["duration"] / 1e7))
        return words
    for attempt in range(6):
        try:
            time.sleep(0.4 * attempt)
            return asyncio.run(go())
        except Exception as e:
            if attempt == 5:
                raise
            print(f"[tts retry {attempt + 1}] {e}", flush=True)
            time.sleep(1.5 * (attempt + 1))


def wav_load(p):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", "48000", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def wav_save(arr, p, ch=1):
    import numpy as np
    arr = np.clip(arr, -1, 1)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", str(ch), "-ar", "48000", "-i", "-", str(p)],
                   input=arr.astype("<f4").tobytes(), check=True)


def pick_sfx(index, ids, kw=None):
    byid = {s["id"]: s for s in index["sounds"]}
    for i in ids:
        if i in byid:
            return ROOT / byid[i]["path"]
    import re
    for s in index["sounds"]:
        if kw and re.search(kw, s["id"]):
            return ROOT / s["path"]
    raise RuntimeError(f"no SFX for {ids}")


def step_audio():
    import numpy as np
    from blender_engine.rhubarb_audio import (SIDE_VOICES, load_locked_voice, run_rhubarb_lipsync,
                                              sanitize_caption_segments, pad_audio_tail_safe)
    ep = load_ep(); lines = ep["audioLines"]
    cfg = load_locked_voice()
    narr = {"voice": cfg["voice"], "rate": cfg.get("ttsRate", cfg.get("rate")), "pitch": cfg.get("ttsPitch", cfg.get("pitch"))}
    tempo = cfg.get("voiceTempo", 1.05)
    d = TMP / "audio"; d.mkdir(parents=True, exist_ok=True)
    clips, shots, words_all, t = [], [], [], 0.0
    gate = "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.02:stop_periods=-1:stop_duration=0.10:stop_threshold=-42dB:stop_silence=0.08"
    reuse = os.environ.get("REUSE_VOICE") == "1"
    for ln in lines:
        i = ln["id"]; mp3 = d / f"l{i:02d}.mp3"; wav = d / f"l{i:02d}.wav"
        if ln["voice"] == "narrator":
            vc, flt = narr, f"atempo={tempo},{gate}"
        else:
            sv = SIDE_VOICES["shout_male"]; vc = {"voice": sv["voice"], "rate": sv["rate"], "pitch": sv["pitch"]}
            flt = f"{gate},volume=4dB,aecho=0.8:0.6:45:0.18"
        if reuse and wav.exists():
            words = []
        else:
            words = tts_line(ln["text"], vc, mp3)
            run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-af", flt, "-ar", "48000", "-ac", "1", str(wav)])
        a = wav_load(wav); dur = len(a) / 48000
        raw_dur = max((w[1] + w[2] for w in words), default=0) / (tempo if ln["voice"] == "narrator" else 1)
        toks = ln["text"].split()
        if len(words) >= len(toks) - 2 and raw_dur > 0:
            sc = dur / raw_dur
            wt = [{"w": w[0].upper(), "start": t + w[1] / (tempo if ln["voice"] == "narrator" else 1) * sc,
                   "end": t + (w[1] + w[2]) / (tempo if ln["voice"] == "narrator" else 1) * sc} for w in words]
        else:
            tot = sum(len(x) for x in toks); c = 0; wt = []
            for x in toks:
                wt.append({"w": x.upper(), "start": t + dur * c / tot, "end": t + dur * (c + len(x)) / tot}); c += len(x)
        for w in wt:
            w["end"] = min(w["end"], t + dur); w["start"] = min(w["start"], w["end"])
        words_all += wt
        clips.append(a); shots.append({**ln, "t0": t, "dur": dur}); t += dur
    voice = np.concatenate(clips); vdur = len(voice) / 48000
    wav_save(voice, d / "voice.wav")
    (d / "dialog.txt").write_text(" ".join(l["text"] for l in lines))
    if reuse and (d / "rhubarb.json").exists():
        cues = json.loads((d / "rhubarb.json").read_text())["mouthCues"]
    else:
        cues = run_rhubarb_lipsync(str(d / "voice.wav"), str(d / "dialog.txt"), str(d / "rhubarb.json"))
    print(f"[audio] voice {vdur:.2f}s, {len(cues)} rhubarb mouth cues")

    # ---- real CC0 SFX + music bed ----
    index = json.loads((ROOT / "assets_cache/sfx/sfx_index.json").read_text())
    def sfx(ids, kw=None): return wav_load(pick_sfx(index, ids, kw))
    WH = ["fast-cloth-whoosh", "air-whoosh", "compressed-air-whoosh"]
    plan = {  # shot -> [(offset, ids, gain)]
        1: [(0.0, ["explosive-impact-whoosh"], .55)], 4: [(0.0, ["explosive-impact-whoosh"], .7), (0.1, ["deep-bass-thump"], .6)],
        5: [(0.0, ["metal-hammer-hit-1", "metallic-grate-hit"], .6)],
        6: [(0.0, ["glitchy-impact", "digital-glitch-hit"], .45)], 8: [(0.0, ["digital-glitch-hit", "glitchy-synth-hit"], .45)],
        11: [(0.0, ["glitchy-synth-hit", "glitchy-impact"], .5)],
        13: [(0.0, ["countdown-beeper", "buzzer", "error-beep"], .5), (1.0, ["countdown-beeper", "buzzer", "error-beep"], .5)],
        16: [(0.0, ["airy-shimmer-riser", "cinematic-strings-riser"], .5), (0.4, ["glockenspiel-success-chime", "bright-bell-chime"], .4)],
    }
    mix = voice.copy(); total = len(mix)
    def put(buf, a, at, g):
        s = int(at * 48000)
        if s >= len(buf): return
        a = a[: len(buf) - s]; buf[s:s + len(a)] += a * g
    for sh in shots:
        n = sh["id"]
        evs = plan.get(n, [(0.0, WH, .30)])
        for off, ids, g in evs:
            put(mix, sfx(ids, "whoosh"), sh["t0"] + off, g)
    t13 = shots[12]["t0"]
    put(mix, sfx(["cinematic-sub-drop", "deep-sub-drop"]), t13 - 0.35, 0.65)   # dramatic low boom
    # music bed (-20 dB under speech) with 0.35s duck before shot 13
    loops = [s for s in index["sounds"] if s.get("loop") and "music" not in s["id"][:0]]
    pref = [s for s in loops if any(k in s["id"] for k in ("pluck", "marimba", "sneak", "groove", "playful", "bounc", "quirk"))]
    if pref or loops:
        bed_src = (pref or loops)[0]; print("[audio] music bed:", bed_src["id"])
        bed = wav_load(ROOT / bed_src["path"]); bed = np.tile(bed, int(total / len(bed)) + 1)[:total]
    else:
        print("[audio] music bed: procedural sneaky marimba/pluck loop")
        sr = 48000
        bpm = 112.0
        step_n = int(sr * 60.0 / bpm / 2)  # 8th notes
        # Subtle D minor sneaky storytelling motif (Hz)
        notes = [146.83, 0, 174.61, 220.00, 196.00, 0, 174.61, 164.81,
                 146.83, 0, 174.61, 220.00, 233.08, 0, 220.00, 174.61]
        bar = np.zeros(step_n * len(notes), dtype=np.float32)
        for idx_n, freq in enumerate(notes):
            if freq <= 0: continue
            ln_s = int(sr * 0.24)
            tt = np.arange(ln_s, dtype=np.float32) / sr
            env_n = np.exp(-tt * 14.0) * (1.0 - np.exp(-tt * 220.0))
            tone = (0.75 * np.sin(2 * math.pi * freq * tt) + 0.25 * np.sin(2 * math.pi * freq * 2 * tt)) * env_n
            pos = idx_n * step_n
            bar[pos:pos + min(ln_s, len(bar) - pos)] += tone[:len(bar) - pos]
        bed = np.tile(bar, int(total / len(bar)) + 1)[:total]
    bed = bed / (np.abs(bed).max() + 1e-6) * 0.10                         # = -20 dB
    env = np.ones(total, dtype=np.float32)
    s0, s1 = int((t13 - 0.35) * 48000), int(t13 * 48000)
    env[s0:s1] = np.linspace(1, 0, s1 - s0); env[s1:s1 + 12000] = np.linspace(0, 1, min(12000, total - s1))
    mix += bed * env
    raw_mix = d / "mix_raw.wav"; wav_save(mix, raw_mix)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_mix), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2", str(d / "mix_ln.wav")])
    pad_audio_tail_safe(str(d / "mix_ln.wav"), str(d / "mix_final.wav"), tail_sec=0.18)
    final_dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(d / "mix_final.wav")],
                                     capture_output=True, text=True).stdout)
    nframes = int(round(final_dur * FPS))
    for k, sh in enumerate(shots):
        sh["f0"] = int(round(sh["t0"] * FPS))
        sh["f1"] = (int(round(shots[k + 1]["t0"] * FPS)) if k + 1 < len(shots) else nframes) - 1
    segs = sanitize_caption_segments([{"start": w["start"], "end": w["end"], "w": w["w"]} for w in words_all], max_words=2)
    meta = {"fps": FPS, "nframes": nframes, "duration": final_dur, "voiceDur": vdur, "shots": shots, "cues": cues, "captions": segs}
    (TMP / "meta.json").write_text(json.dumps(meta))
    print(f"[audio] final audio {final_dur:.3f}s (voice {vdur:.3f} + 0.18 tail), {nframes} frames")


# ---------------- 2D overlays (callouts + captions) ----------------
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def _font(sz):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, sz)

def callout_color(t):
    if "✓" in t: return (60, 220, 110)
    if any(k in t for k in ("BOOM", "NO ", "FREEZE", "DON'T", "CAN'T", "EXPLOSION", "VOLTAGE")): return (255, 77, 77)
    if "A.M." in t: return (255, 255, 255)
    return (255, 212, 59)

def spring(f):  # 6-frame spring pop
    if f < 0: return 0.0
    if f >= 6: return 1.0
    return [0.35, 0.75, 1.14, 1.08, 0.97, 1.0][f]

def text_layer(txt, size, fill, max_w, outline=(11, 10, 12), stroke=None):
    from PIL import Image, ImageDraw, ImageFilter
    f = _font(size)
    while f.getlength(txt) > max_w and size > 30:
        size -= 4; f = _font(size)
    stroke = stroke or max(6, size // 8)
    wd, ht = int(f.getlength(txt)) + stroke * 2 + 30, size + stroke * 2 + 40
    lay = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    sh = Image.new("RGBA", (wd, ht), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((wd // 2 + 4, ht // 2 + 8), txt, font=f, fill=(0, 0, 0, 150), anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(lay).text((wd // 2, ht // 2), txt, font=f, fill=fill + (255,), anchor="mm", stroke_width=stroke, stroke_fill=outline + (255,))
    return lay

_cache = {}
def overlay(img, meta, f):
    """img: PIL RGB at 1080x1920; draws callout (14-24% from top) + caption (22% from bottom)."""
    from PIL import Image
    shot = next(s for s in meta["shots"] if s["f0"] <= f <= s["f1"])
    pf = f - shot["f0"]
    sc = spring(pf)
    if sc > 0:
        key = ("c", shot["id"])
        if key not in _cache:
            _cache[key] = text_layer(shot["callout"], 124, callout_color(shot["callout"]), int(W1 * 0.86))
        lay = _cache[key]
        lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.LANCZOS)
        img.paste(lay, (W1 // 2 - lay.width // 2, int(H1 * 0.19) - lay.height // 2), lay)
    t = f / FPS
    seg = next((s for s in meta["captions"] if s["start"] - 0.02 <= t <= s["end"] + 0.04), None)
    if seg:
        ws = seg["words"]; cx0 = int(W1 * 0.85 / 2)
        act = max(0, max([i for i, w in enumerate(ws) if w["start"] - 0.02 <= t] or [0]))
        layers = []
        for i, w in enumerate(ws):
            col = (255, 212, 59) if i == act else (255, 255, 255)
            lay = text_layer(w["w"], 84, col, int(W1 * 0.4))
            if i == act:
                pop = 1.08 if (t - w["start"]) < 0.12 else 1.0
                lay = lay.resize((int(lay.width * pop), int(lay.height * pop)), Image.LANCZOS)
            layers.append(lay)
        gap = 10; tw = sum(l.width for l in layers) + gap * (len(layers) - 1)
        x = cx0 - tw // 2; yc = int(H1 * 0.78)
        for lay in layers:
            img.paste(lay, (x, yc - lay.height // 2), lay); x += lay.width + gap
    return img


def blender_cmd(args):
    return [str(ROOT / "tools_bin/blender/blender"), "-b", "--python", str(Path(__file__).resolve()), "--"] + args


def render_shots(shots, extra, workers=4, tag="frames"):
    procs, pending = [], list(shots)
    t0 = time.time()
    while pending or procs:
        while pending and len(procs) < workers:
            n = pending.pop(0)
            log = open(TMP / f"blender_{tag}_{n:02d}.log", "w")
            procs.append((n, subprocess.Popen(blender_cmd(["shot", str(n), "--threads", "1"] + extra), stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)))
        for n, p in list(procs):
            if p.poll() is not None:
                procs.remove((n, p)); print(f"[blender] shot {n:02d} exit {p.returncode} ({time.time() - t0:.0f}s)", flush=True)
                if p.returncode: raise SystemExit(f"shot {n} failed; see {TMP}/blender_{tag}_{n:02d}.log")
        time.sleep(1)


def step_qa():
    from PIL import Image, ImageDraw
    meta = json.loads((TMP / "meta.json").read_text())
    d = TMP / "qa"; d.mkdir(parents=True, exist_ok=True)
    render_shots([s["id"] for s in meta["shots"]], ["--still", "--out", str(d), "--width", "540", "--height", "960", "--samples", "20"], tag="qa")
    cell_w, cell_h = 540, 960
    sheet = Image.new("RGB", (cell_w * 4, cell_h * 4))
    for s in meta["shots"]:
        im = Image.open(d / f"still_{s['id']:02d}.png").convert("RGB")
        im = im.resize((W1, H1), Image.LANCZOS)
        f = s["f0"] + min(12, s["f1"] - s["f0"])
        im = overlay(im, meta, f).resize((cell_w, cell_h), Image.LANCZOS)
        k = s["id"] - 1; sheet.paste(im, ((k % 4) * cell_w, (k // 4) * cell_h))
    out = EP / "qa_contact_sheet.png"; sheet.save(out)
    sheet.resize((1620, 2880), Image.LANCZOS).save(TMP / "qa_contact_sheet_small.png")
    print("[qa] wrote", out)


def step_full(step=2):
    import numpy as np
    from PIL import Image
    meta = json.loads((TMP / "meta.json").read_text())
    t0 = time.time()
    fd = TMP / "frames"
    render_shots([s["id"] for s in meta["shots"]], ["--out", str(fd), "--step", str(step), "--width", str(W0), "--height", str(H0), "--samples", "32"])
    print(f"[full] Cycles render {time.time() - t0:.0f}s", flush=True)
    out = EP / "EP004_FINAL.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W1}x{H1}", "-r", str(FPS), "-i", "-",
                            "-i", str(TMP / "audio/mix_final.wav"), "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    last_key, last_img = None, None
    for f in range(meta["nframes"]):
        s = next(s for s in meta["shots"] if s["f0"] <= f <= s["f1"])
        src = s["f0"] + ((f - s["f0"]) // step) * step
        key = (s["id"], src)
        if key != last_key:
            last_img = Image.open(fd / f"s{s['id']:02d}" / f"frame_{src:04d}.png").convert("RGB").resize((W1, H1), Image.LANCZOS)
            last_key = key
        enc.stdin.write(overlay(last_img.copy(), meta, f).tobytes())
    enc.stdin.close(); enc.wait()
    print(f"[full] total {time.time() - t0:.0f}s -> {out}")
    write_post_this(meta)


def write_post_this(meta):
    ep = load_ep(); thumb = meta["shots"][0]["t0"] + 1.2
    (EP / "EP004_POST_THIS.txt").write_text(
        f"TITLE:\n{ep['title']}\n\nDESCRIPTION:\n{ep['description']}\n\nPINNED COMMENT:\n{ep['pinnedComment']}\n\n"
        f"BEST THUMBNAIL TIMESTAMP: 00:01.2 (Shot 1, {thumb:.2f}s) — {ep['thumbnailHint']}\n", encoding="utf-8")


def _load_rgba(p):
    from PIL import Image
    return Image.open(p).convert("RGBA")


def _paste_rot(dst, img, cx, cy, pivot_px, angle_deg, scale=1.0):
    from PIL import Image
    if scale != 1.0:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)
        pivot_px = (pivot_px[0] * scale, pivot_px[1] * scale)
    # Pad canvas around pivot so rotation doesn't clip or shift pivot
    pad = int(max(img.width, img.height) * 1.4)
    c = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    c.paste(img, (int(pad - pivot_px[0]), int(pad - pivot_px[1])), img)
    r = c.rotate(angle_deg, resample=Image.BICUBIC, center=(pad, pad))
    dst.alpha_composite(r, (int(cx - pad), int(cy - pad)))


def _contact_shadow_img(rx, ry):
    from PIL import Image, ImageDraw, ImageFilter
    sh = Image.new("RGBA", (rx * 4, ry * 4), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((rx, ry, rx * 3, ry * 3), fill=(18, 22, 48, 125))
    return sh.filter(ImageFilter.GaussianBlur(radius=max(6, ry // 2)))


def _paste_rot_cached(dst, img, cx, cy, pivot_px, angle_deg):
    from PIL import Image
    pad = int(max(img.width, img.height) * 1.05)
    c = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    c.paste(img, (int(pad - pivot_px[0]), int(pad - pivot_px[1])), img)
    r = c.rotate(angle_deg, resample=Image.BILINEAR, center=(pad, pad))
    dst.alpha_composite(r, (int(cx - pad), int(cy - pad)))


def step_fast():
    """Render 16 crisp Cycles 720x1280 20-sample clean plates, then composite silky 30fps EP004_FINAL.mp4."""
    from PIL import Image
    meta = json.loads((TMP / "meta.json").read_text())
    pd = TMP / "plates"; pd.mkdir(parents=True, exist_ok=True)
    missing = [s["id"] for s in meta["shots"] if not (pd / f"still_{s['id']:02d}.png").exists()]
    if missing:
        t0 = time.time()
        print(f"[fast] Rendering {len(missing)} Cycles 720x1280 clean plates...", flush=True)
        render_shots(missing, ["--still", "--hide-chars", "--out", str(pd), "--width", str(W0), "--height", str(H0), "--samples", "20"], workers=4, tag="plate")
        print(f"[fast] Plates done in {time.time() - t0:.0f}s", flush=True)

    # Load crisp 2.5D puppet parts once
    legs_src = _load_rgba(PARTS / "legs.png")
    torso_src = _load_rgba(PARTS / "torso_hoodie.png")
    arm_l_src = _load_rgba(PARTS / "arm_left.png")
    arm_r_src = _load_rgba(PARTS / "arm_right.png")
    heads_src = {e: _load_rgba(PARTS / f"head_{e}.png") for e in set(EXPR.values())}
    mouths_src = {c: _load_rgba(PARTS / f"mouth_{c}.png") for c in "ABCDEFGHX"}
    uncle_src = _load_rgba(ROOT / "assets_cache/uncle.png")

    # Pre-scale puppet cache per character scale
    part_cache = {}
    def get_parts(sc):
        if sc not in part_cache:
            s_ = sc * 1.15
            part_cache[sc] = {
                "s": s_,
                "sh": _contact_shadow_img(int(115 * sc), int(26 * sc)),
                "lg": legs_src.resize((int(legs_src.width * s_), int(legs_src.height * s_)), Image.LANCZOS),
                "tr": torso_src.resize((int(torso_src.width * s_), int(torso_src.height * s_)), Image.LANCZOS),
                "al": arm_l_src.resize((int(arm_l_src.width * s_), int(arm_l_src.height * s_)), Image.LANCZOS),
                "ar": arm_r_src.resize((int(arm_r_src.width * s_), int(arm_r_src.height * s_)), Image.LANCZOS),
                "hd": {e: h.resize((int(360 * s_), int(340 * s_)), Image.LANCZOS) for e, h in heads_src.items()},
                "mo": {c: m.resize((int(92 * s_), int(69 * s_)), Image.LANCZOS) for c, m in mouths_src.items()},
            }
        return part_cache[sc]

    us = 1.18
    uncle_sh = _contact_shadow_img(int(145 * us), int(30 * us))
    uncle_ui = uncle_src.resize((int(uncle_src.width * us), int(uncle_src.height * us)), Image.LANCZOS)
    uncle_mo = {c: m.resize((int(88 * us), int(66 * us)), Image.LANCZOS) for c, m in mouths_src.items()}

    plates = {s["id"]: Image.open(pd / f"still_{s['id']:02d}.png").convert("RGB").resize((W1, H1), Image.LANCZOS) for s in meta["shots"]}

    # Pre-cache callout and caption word layers (eliminates thousands of GaussianBlurs!)
    callout_cache = {}
    word_cache = {}
    def get_word(w, active):
        k = (w, active)
        if k not in word_cache:
            col = (255, 212, 59) if active else (255, 255, 255)
            word_cache[k] = text_layer(w, 84, col, int(W1 * 0.4))
        return word_cache[k]

    def fast_overlay(img, shot, f):
        pf = f - shot["f0"]
        sc = spring(pf)
        if sc > 0:
            sid_ = shot["id"]
            if sid_ not in callout_cache:
                callout_cache[sid_] = text_layer(shot["callout"], 124, callout_color(shot["callout"]), int(W1 * 0.86))
            lay = callout_cache[sid_]
            if sc != 1.0:
                lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BILINEAR)
            img.paste(lay, (W1 // 2 - lay.width // 2, int(H1 * 0.19) - lay.height // 2), lay)
        t = f / FPS
        seg = next((sg for sg in meta["captions"] if sg["start"] - 0.02 <= t <= sg["end"] + 0.04), None)
        if seg:
            ws = seg["words"]; cx0 = int(W1 * 0.85 / 2)
            act = max(0, max([i for i, w in enumerate(ws) if w["start"] - 0.02 <= t] or [0]))
            layers = []
            for i, w in enumerate(ws):
                lay = get_word(w["w"], i == act)
                if i == act and (t - w["start"]) < 0.12:
                    lay = lay.resize((int(lay.width * 1.08), int(lay.height * 1.08)), Image.BILINEAR)
                layers.append(lay)
            gap = 10; tw = sum(l.width for l in layers) + gap * (len(layers) - 1)
            x = cx0 - tw // 2; yc = int(H1 * 0.78)
            for lay in layers:
                img.paste(lay, (x, yc - lay.height // 2), lay); x += lay.width + gap
        return img

    def cue_at(t):
        for c in meta["cues"]:
            if c["start"] <= t <= c["end"]:
                return c["value"]
        return "X"

    t_enc = time.time()
    out = EP / "EP004_FINAL.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W1}x{H1}", "-r", str(FPS), "-i", "-",
                            "-i", str(TMP / "audio/mix_final.wav"), "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)

    for f in range(meta["nframes"]):
        s = next(s for s in meta["shots"] if s["f0"] <= f <= s["f1"])
        sid = s["id"]; lf = f - s["f0"]; dur_f = max(1, s["f1"] - s["f0"] + 1); t = f / FPS
        uncle_shot = s["voice"] == "shout_male"
        emphasis = sid in (1, 4, 6, 11, 13, 15, 16) or uncle_shot
        half = lf >= int(3.4 * FPS)
        p = (lf - int(3.4 * FPS)) / max(1, dur_f - int(3.4 * FPS)) if half else lf / max(1, min(dur_f, int(3.4 * FPS)))
        zoom = (1.06 + 0.05 * p) if half else (1.0 + 0.06 * p)
        cx_crop = int(W1 * (0.48 if half else 0.50))
        cw, ch = int(W1 / zoom), int(H1 / zoom)
        x0 = max(0, min(W1 - cw, cx_crop - cw // 2))
        y0 = max(0, min(H1 - ch, (H1 - ch) // 2))
        bg = plates[sid].crop((x0, y0, x0 + cw, y0 + ch)).resize((W1, H1), Image.BILINEAR)
        if sid == 16:
            phase = ((lf // 6) % 2)
            tint = Image.new("RGB", (W1, H1), (255, 45, 45) if phase == 0 else (40, 95, 255))
            bg = Image.blend(bg, tint, 0.08)

        frame = bg.convert("RGBA")
        u = min(1.0, lf / 10.0)
        slide = math.exp(-5.0 * u) * math.cos(10.0 * u) * -140 if lf < 14 else 0.0
        bob = math.sin(lf * 2 * math.pi / 15.0) * 9.0
        mval = cue_at(t)

        def draw_pip(px, foot_y, sc, speaking, emp):
            pc = get_parts(sc); s_ = pc["s"]
            sh_i = pc["sh"]
            frame.alpha_composite(sh_i, (int(px - sh_i.width // 2), int(foot_y + 6 - sh_i.height // 2)))
            sh_y = foot_y - int(420 * s_) + bob
            wave_r = (math.sin(t * 7.5) * 18 + 122) if emp else (-14 + math.sin(t * 3.0) * 5)
            wave_l = 14 + math.sin(t * 3.0 + 1.1) * 5
            _paste_rot_cached(frame, pc["al"], px - int(108 * s_), sh_y, (65 * s_, 26 * s_), -wave_l)
            _paste_rot_cached(frame, pc["ar"], px + int(108 * s_), sh_y, (55 * s_, 26 * s_), wave_r)
            lg = pc["lg"]; frame.alpha_composite(lg, (int(px - lg.width // 2), int(foot_y - lg.height + 16 * s_)))
            tr = pc["tr"]; frame.alpha_composite(tr, (int(px - tr.width // 2), int(foot_y - int(515 * s_) + bob)))
            hd = pc["hd"][EXPR[sid]]; hx, hy = int(px - hd.width // 2), int(foot_y - int(790 * s_) + bob)
            frame.alpha_composite(hd, (hx, hy))
            mo = pc["mo"][mval if speaking else "X"]
            frame.alpha_composite(mo, (int(px - mo.width // 2), int(hy + int(222 * s_))))

        if uncle_shot:
            draw_pip(int(W1 * 0.27 + slide * 0.5), int(H1 * 0.74), 0.78, False, False)
            ubob = math.sin(lf * 2 * math.pi / 9.0) * 12.0
            ux, uy = int(W1 * 0.70 - slide * 0.6), int(H1 * 0.73)
            frame.alpha_composite(uncle_sh, (int(ux - uncle_sh.width // 2), int(uy + 8 - uncle_sh.height // 2)))
            top_y = int(uy - uncle_ui.height + ubob)
            frame.alpha_composite(uncle_ui, (int(ux - uncle_ui.width // 2), top_y))
            mo = uncle_mo[mval]
            frame.alpha_composite(mo, (int(ux - mo.width // 2), int(top_y + int(182 * us))))
        else:
            draw_pip(int(W1 * 0.30 + slide), int(H1 * 0.75), 1.0, True, emphasis)

        rgb = fast_overlay(frame.convert("RGB"), s, f)
        enc.stdin.write(rgb.tobytes())
        if f % 300 == 0:
            print(f"[fast] frame {f}/{meta['nframes']} ({time.time() - t_enc:.1f}s)", flush=True)

    enc.stdin.close(); enc.wait()
    write_post_this(meta)
    print(f"[fast] total encode {time.time() - t_enc:.1f}s -> {out}", flush=True)


# =====================================================================
#                           BLENDER SIDE
# =====================================================================
def blender_main(argv):
    import argparse
    import bpy
    from mathutils import Vector, Quaternion
    for sp in ("/usr/lib/python3/dist-packages", "/usr/local/lib/python3.12/dist-packages"):
        if Path(sp).exists() and sp not in sys.path: sys.path.append(sp)
    from blender_engine.assets_downloader import import_glb_normalized
    from blender_engine.lookdev_studio import setup_studio_cycles, set_world_hdri, add_soft_studio_lights
    from blender_engine.pip_puppet_25d import _make_lit_cutout_plane, animate_damped_spring_move, apply_idle_bounce

    ap = argparse.ArgumentParser()
    ap.add_argument("cmd"); ap.add_argument("n", type=int)
    ap.add_argument("--out"); ap.add_argument("--step", type=int, default=2); ap.add_argument("--still", action="store_true")
    ap.add_argument("--width", type=int, default=W0); ap.add_argument("--height", type=int, default=H0)
    ap.add_argument("--samples", type=int, default=32); ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--hide-chars", action="store_true")
    a = ap.parse_args(argv)
    meta = json.loads((TMP / "meta.json").read_text())
    shot = meta["shots"][a.n - 1]; f0, f1 = shot["f0"], shot["f1"]
    sid = shot["set"]; uncle_shot = shot["voice"] == "shout_male"

    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_studio_cycles(a.width, a.height, FPS, a.samples)
    sc = bpy.context.scene
    sc.render.threads_mode = "FIXED"; sc.render.threads = a.threads
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.film_transparent = False
    mood = shot["mood"]
    set_world_hdri(str(ROOT / "assets_cache/hdris" / f"{shot['hdri']}_1k.hdr"), strength={"nightBlue": 0.45, "sunset": 0.35}.get(mood, 0.32))
    add_soft_studio_lights(mood)
    sc.view_settings.exposure = {"nightBlue": 0.05, "sunset": -0.65}.get(mood, -0.75)
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.cycles.adaptive_threshold = 0.08
    sc.cycles.use_fast_gi = True

    def mat(name, rgb, rough=0.8, emit=0.0, bump=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
        if bump:
            n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 40
            bm = nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = bump
            nt.links.new(n.outputs["Fac"], bm.inputs["Height"]); nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
        return m

    def box(name, size, loc, m, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object
        o.name = name; o.scale = size; o.rotation_euler = rot; o.data.materials.append(m); return o

    def prim(kind, name, loc, scale, m):
        {"sphere": lambda: bpy.ops.mesh.primitive_uv_sphere_add(location=loc, segments=24, ring_count=12),
         "cone": lambda: bpy.ops.mesh.primitive_cone_add(location=loc, vertices=24),
         "cyl": lambda: bpy.ops.mesh.primitive_cylinder_add(location=loc, vertices=32),
         "torus": lambda: bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=1, minor_radius=0.04)}[kind]()
        o = bpy.context.active_object; o.name = name; o.scale = scale; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True
        return o

    def model(mid, loc, h, rot=0.0):
        p = ROOT / "assets_cache/models" / mid / f"{mid}.gltf"
        try:
            if not p.exists(): raise FileNotFoundError(p)
            return import_glb_normalized(str(p), mid, location=loc, target_height=h, rot_z_deg=rot)
        except Exception as e:
            print("[model fallback]", mid, e)
            return box(mid + "_fb", (h * .6, h * .6, h), (loc[0], loc[1], loc[2] + h / 2), mat(mid, (0.6, 0.45, 0.3)))

    def flicker(obj, base, amp=0.18, seed=0, every=2):
        for f in range(f0, f1 + 1, every):
            k = 1 + amp * math.sin(f * 0.9 + seed) * math.cos(f * 0.37 + seed * 2)
            obj.scale = (base[0] * (2 - k), base[1] * (2 - k), base[2] * k); obj.keyframe_insert("scale", frame=f)

    # ---------------- environment ----------------
    night = mood == "nightBlue"
    wall_rgb = (0.20, 0.24, 0.42) if night else (0.88, 0.72, 0.52)
    floor_rgb = (0.10, 0.12, 0.2) if night else (0.55, 0.38, 0.26)
    room = sid.split("_")[0]
    if room == "street":
        box("Floor", (30, 30, 0.1), (0, 0, -0.05), mat("asphalt", (0.07, 0.08, 0.11) if night else (0.13, 0.14, 0.17), 0.28, bump=0.15))
        box("Curb", (14, 0.4, 0.2), (0, 3.2, 0.1), mat("curb", (0.5, 0.5, 0.55), 0.8, bump=0.1))
        box("Fence", (14, 0.25, 1.6), (0, 4.5, 0.8), mat("fence", (0.45, 0.25, 0.2) if not night else (0.2, 0.15, 0.3), 0.85, bump=0.2))
    else:
        box("Floor", (30, 30, 0.1), (0, 0, -0.05), mat("floor", floor_rgb, 0.55, bump=0.12))
        box("Wall", (16, 0.2, 9), (0, 3.4, 4.0), mat("wall", wall_rgb, 0.85, bump=0.08))
    # props
    if room == "kitchen":
        box("Counter", (1.7, 0.9, 0.9), (1.0, 1.4, 0.45), mat("counter", (0.35, 0.22, 0.17), 0.6, bump=0.1))
        box("Top", (1.8, 1.0, 0.06), (1.0, 1.4, 0.93), mat("top", (0.8, 0.8, 0.82), 0.35))
        model("brass_pot_02", (1.0, 1.4, 0.96), 0.32)
        model("modern_ceiling_lamp_01", (1.0, 1.4, 3.1), 0.7)
        pot = Vector((1.0, 1.4, 1.3))
        fire_on = sid in ("kitchen_hook", "kitchen_pan", "kitchen_uncle_shout", "kitchen_fireball")
        if fire_on:
            big = sid == "kitchen_fireball"
            fm = mat("fire", (1.0, 0.22, 0.02), 0.5, emit=2.8); fm2 = mat("fire2", (1.0, 0.65, 0.08), 0.5, emit=4.2)
            fl = prim("cone", "Flame", (pot.x, pot.y, pot.z), (0.2, 0.2, 0.55), fm); fl.location.z = pot.z + 0.27
            flicker(fl, (0.2, 0.2, 0.55)); fi = prim("cone", "FlameIn", (pot.x, pot.y, pot.z + 0.2), (0.11, 0.11, 0.38), fm2); flicker(fi, (0.11, 0.11, 0.38), seed=2)
            for k in range(6):  # rising sparks
                sp = prim("sphere", f"Spark{k}", (pot.x, pot.y, pot.z), (0.025,) * 3, fm2)
                for j, f in enumerate(range(f0 - 12 + k * 4, f1 + 14, 12)):
                    sp.location = (pot.x + 0.18 * math.sin(k * 2.1 + j), pot.y, pot.z + 0.3); sp.keyframe_insert("location", frame=f)
                    sp.location = (pot.x + 0.3 * math.sin(k * 1.3 + j * 2), pot.y, pot.z + 1.5 + 0.1 * k); sp.keyframe_insert("location", frame=f + 12)
            if big:  # fireball surges to ceiling
                fb = prim("sphere", "Fireball", (pot.x, pot.y - 0.2, pot.z + 0.3), (0.3, 0.3, 0.3), fm)
                for f, s_ in ((f0, 0.3), (f0 + 20, 0.7), (f1, 1.5)):
                    fb.scale = (s_, s_, s_ * 1.8); fb.location.z = pot.z + 0.3 + s_ * 1.2; fb.keyframe_insert("scale", frame=f); fb.keyframe_insert("location", frame=f)
        if sid == "kitchen_lid_safe":
            prim("cyl", "Lid", (pot.x, pot.y, 1.30), (0.22, 0.22, 0.015), mat("lid", (0.75, 0.75, 0.8), 0.3))
    elif room == "street":
        hyd = model("fire_hydrant", (1.2, 1.6, 0), 0.9)
        for obj in list(bpy.data.objects):
            if "aged" in obj.name.lower():
                obj.hide_render = True; obj.hide_viewport = True
        if sid in ("street_wire", "street_feet_close", "street_rings", "street_shuffle"):
            wm = mat("wire", (0.05, 0.05, 0.06), 0.5); zap = mat("zap", (0.3, 0.8, 1.0), 0.4, emit=20)
            for k in range(7):
                box(f"wire{k}", (0.5, 0.05, 0.05), (-1.8 + k * 0.45, 1.8 + 0.1 * math.sin(k), 0.04 + 0.03 * k % 2), wm, rot=(0, 0, math.sin(k) * 0.3))
            sp = prim("sphere", "Zap", (-0.2, 1.8, 0.12), (0.12, 0.12, 0.12), zap); flicker(sp, (0.12, 0.12, 0.12), 0.5, every=2)
        if sid == "street_rings":
            rm = mat("ring", (0.2, 0.9, 1.0), 0.4, emit=25)
            for k in range(4):
                rg = prim("torus", f"Ring{k}", (1.2, 1.6, 0.03), (0.4, 0.4, 0.4), rm)
                for f in range(f0, f1 + 1, 3):
                    ph = ((f - f0) / 24 + k / 4) % 1; s_ = 0.4 + ph * 2.0
                    rg.scale = (s_, s_, s_ * 0.5); rg.keyframe_insert("scale", frame=f)
    elif room == "desk":
        model("metal_office_desk", (1.0, 1.4, 0), 0.95)
        model("dining_chair_02", (-1.9, 1.5, 0), 0.95, rot=20)
        mm = mat("susp", (0.6, 0.62, 0.7), 0.3)
        box("Metal", (0.4, 0.25, 0.08), (1.0, 1.3, 1.02), mm)
        if sid == "desk_clamp":
            sp = prim("sphere", "Zap", (1.0, 1.3, 1.12), (0.1, 0.1, 0.1), mat("zap", (0.3, 0.8, 1.0), 0.4, emit=22)); flicker(sp, (0.1, 0.1, 0.1), 0.6)
    elif room == "bedroom":
        model("wooden_bookshelf_worn", (-1.9, 2.8, 0), 2.1)
        model("Lantern_01", (-0.9, 1.4, 0), 0.45)
        box("Stand", (0.5, 0.4, 0.5), (1.5, 1.4, 0.25), mat("stand", (0.3, 0.2, 0.15), 0.7))
        model("alarm_clock_01", (1.5, 1.4, 0.5), 0.22)
        model("modern_ceiling_lamp_01", (0.3, 1.4, 3.3), 0.6)
        box("Door", (0.95, 0.1, 2.1), (0.6, 3.2, 1.05), mat("door", (0.35, 0.25, 0.2), 0.7, bump=0.1))
        if sid in ("bedroom_door_reach", "bedroom_hot_door"):
            crack = prim("cyl", "Crack", (0.6, 3.1, 0.03), (0.47, 0.02, 0.02), mat("crack", (1.0, 0.28, 0.02), 0.5, emit=8.0))
            crack.rotation_euler = (0, math.radians(90), 0); crack.scale = (0.03, 0.03, 0.47); crack.rotation_euler = (0, math.radians(90), 0)
            flicker(crack, (0.03, 0.03, 0.47), 0.3)
        if sid == "bedroom_rescue_loop":
            box("WinFrame", (1.3, 0.08, 1.5), (-1.0, 3.25, 1.9), mat("frame", (0.9, 0.9, 0.9), 0.6))
            red, blue = mat("red", (1, 0.1, 0.1), 0.5, emit=3.5), mat("blue", (0.1, 0.3, 1), 0.5, emit=3.5)
            pane = box("Pane", (1.1, 0.05, 1.3), (-1.0, 3.18, 1.9), red)
            ln = bpy.data.lights.new("Rescue", "AREA"); ln.energy = 65; ln.size = 2; ln.color = (1, 0.2, 0.2)
            lo = bpy.data.objects.new("Rescue", ln); bpy.context.collection.objects.link(lo); lo.location = (-1.0, 2.6, 1.9); lo.rotation_euler = (math.radians(90), 0, 0)
            for f in range(f0, f1 + 1, 6):
                phase = ((f - f0) // 6) % 2
                ln.color = (1, 0.15, 0.15) if phase == 0 else (0.15, 0.3, 1); ln.keyframe_insert("color", frame=f)
                pane.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*ln.color, 1)
                pane.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].keyframe_insert("default_value", frame=f)

    # ---------------- characters ----------------
    K = 0.0020
    cues = [c for c in meta["cues"] if c["end"] * FPS >= f0 and c["start"] * FPS <= f1 + 1]
    def cutout(name, path, w_px, h_px, parent, loc, k=K):
        return _make_lit_cutout_plane(name, str(path), w_px * k, h_px * k, parent=parent, loc=loc)

    def mouth_set(root, mouths_dir_prefix, loc, k, speaking, y):
        planes = {}
        shapes = "ABCDEFGHX" if speaking else "X"
        for s_ in shapes:
            p = cutout(f"mouth{s_}", PARTS / f"mouth_{s_}.png", 120, 90, root, (loc[0], y, loc[1]), k)
            planes[s_] = p
        if speaking:
            seq = [(max(f0, int(round(c["start"] * FPS))), c["value"]) for c in cues] or [(f0, "X")]
            if seq[0][0] > f0: seq.insert(0, (f0, "X"))
            for fr, v in seq:
                for s_, p in planes.items():
                    p.hide_render = s_ != v; p.keyframe_insert("hide_render", frame=fr)
                    p.hide_viewport = p.hide_render
            for p in planes.values():
                for fc in p.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
        return planes

    def make_pip(x, scale, speaking, emphasis):
        root = bpy.data.objects.new("PipRoot", None); bpy.context.collection.objects.link(root)
        root.scale = (scale,) * 3
        cutout("legs", PARTS / "legs.png", 240, 300, root, (0, 0, 0.30))
        cutout("torso", PARTS / "torso_hoodie.png", 360, 400, root, (0, -0.01, 0.92))
        cutout("head", PARTS / f"head_{EXPR[a.n]}.png", 360, 340, root, (0, -0.03, 1.56))
        mouth_set(root, "", (0, 1.9 - 262 * K - 0.0), K * 0.8, speaking, -0.04)
        # arms tucked behind torso shoulders, swinging outward/upward cleanly
        for side, sx in (("arm_left", -0.22), ("arm_right", 0.22)):
            piv = bpy.data.objects.new("pivot_" + side, None); bpy.context.collection.objects.link(piv); piv.parent = root
            piv.location = (sx, 0.005, 1.15)
            arm = cutout(side, PARTS / f"{side}.png", 120, 300, piv, (0, 0, 0))
            arm.location = (0, 0, -0.22)
            for f in range(f0, f1 + 1, 3):
                t = (f - f0) / FPS
                if side == "arm_right" and emphasis:
                    base = math.radians(-115)  # outward & up wave/point (clear of face)
                else:
                    base = math.radians(18) if sx < 0 else math.radians(-18)
                piv.rotation_euler = (0, base + math.sin(t * (7 if emphasis else 3) + (sx > 0)) * (0.28 if emphasis else 0.06), 0)
                piv.keyframe_insert("rotation_euler", index=1, frame=f)
        root.location = (x - 0.6, 0, 0); animate_damped_spring_move(root, f0, f0 + 10, (x - 0.6, 0, 0), (x, 0, 0), 0.10)
        apply_idle_bounce(root, f0 + 10, f1, amp=0.03, period_frames=15)
        return root

    emphasis = a.n in (1, 4, 6, 11, 13, 15, 16) or uncle_shot
    if uncle_shot:
        if not a.hide_chars:
            make_pip(-1.05, 0.72, False, False)
            unc = bpy.data.objects.new("UncleRoot", None); bpy.context.collection.objects.link(unc)
            uk = 0.0040
            cutout("uncle", ROOT / "assets_cache/uncle.png", 360, 560, unc, (0, -0.02, 560 * uk / 2), k=uk)
            mouth_set(unc, "", (0.0, 560 * uk - 215 * uk), 0.0032, True, -0.05)
            unc.location = (0.60, 0.3, 0); animate_damped_spring_move(unc, f0, f0 + 8, (1.4, 0.3, 0), (0.60, 0.3, 0), 0.1)
            apply_idle_bounce(unc, f0 + 8, f1, amp=0.05, period_frames=9)
        focus = Vector((-0.20, 0, 1.35))
    else:
        if not a.hide_chars:
            make_pip(-0.45, 1.0, True, emphasis)
        focus = Vector((0.20, 0, 1.35))

    # ---------------- camera: <=3.5s per angle, intentional cuts, slow push-in ----------------
    cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); bpy.context.collection.objects.link(cam)
    sc.camera = cam; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 8.0
    presets = [  # (offset from focus, lens, roll deg) - pulled back so Pip never clips edges
        ((0.0, -7.8, 0.4), 46, 0), ((0.2, -6.2, 0.15), 46, 0), ((-0.9, -6.6, -0.6), 40, -2), ((1.1, -6.8, 0.2), 42, 2),
        ((-0.3, -6.8, -0.4), 45, 1.5), ]
    if uncle_shot: presets = [((0.4, -7.2, -0.3), 38, -2), ((-0.4, -6.8, 0.2), 40, 2), ((0.0, -7.4, -0.4), 36, 0)]
    seg_f = int(3.4 * FPS); nseg = max(1, math.ceil((f1 - f0 + 1) / seg_f)); L = (f1 - f0 + 1) / nseg
    for i in range(nseg):
        a0, a1 = int(f0 + i * L), int(f0 + (i + 1) * L) - 1
        off, lens, roll = presets[(i + a.n) % len(presets)]
        for fr, push in ((a0, 0.0), (a1, 0.07)):
            loc = focus + Vector(off) * (1 - push); cam.location = loc
            d = (focus - loc); q = d.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))
            cam.rotation_euler = q.to_euler(); cam_d.lens = lens; cam_d.dof.focus_distance = d.length
            cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_euler", frame=fr)
            cam_d.keyframe_insert("lens", frame=fr); cam_d.dof.keyframe_insert("focus_distance", frame=fr)
        if i: pass

    # ---------------- render ----------------
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.still:
        sc.frame_set(f0 + min(12, f1 - f0)); sc.render.filepath = str(out / f"still_{a.n:02d}.png")
        bpy.ops.render.render(write_still=True)
    else:
        d = out / f"s{a.n:02d}"; d.mkdir(parents=True, exist_ok=True)
        sc.frame_step = a.step; sc.render.filepath = str(d / "frame_")
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    try:
        import bpy  # noqa
        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False
    if IN_BLENDER:
        blender_main(sys.argv[sys.argv.index("--") + 1:])
    else:
        TMP.mkdir(parents=True, exist_ok=True)
        os.chdir(ROOT)
        cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
        if cmd in ("assets", "all"): step_assets()
        if cmd in ("audio", "all"): step_audio()
        if cmd == "qa": step_qa()
        if cmd == "full": step_full(int(sys.argv[2]) if len(sys.argv) > 2 else 2)
        if cmd == "fast": step_fast()
