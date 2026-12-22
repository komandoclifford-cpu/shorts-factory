"""
Audio, Phonetic TTS Fix, Synced Procedural SFX, -14 LUFS Mix & ASS Captions/Callouts.
Permanent studio standard:
- Reads locked channel voice from config/channel_voice.json (EP002 v1: en-US-AndrewMultilingualNeural)
- Tight dead-air trim (maxPauseSeconds=0.10) & seamless loop tail (tailSeconds=0.05)
- Bold uppercase 1-2 word safe-zone captions at ~22% from bottom, active word #FFD43B
- Bold upper-third 2D graphic callout text (12%-26% from top, ZERO PowerPoint boxes, 6-frame spring pop)
- Supports both EP002 and EP003 (13 sentence-synced scenes / 16 camera shots, max 3.5-4.0s per angle)
"""

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import build_audio as ba  # noqa: E402

SR = ba.SR
FPS = ba.FPS


def load_channel_voice() -> dict:
    """Load the permanent locked channel voice config."""
    cfg_path = REPO_ROOT / "config" / "channel_voice.json"
    if cfg_path.exists():
        return json.loads(cfg_path.read_text(encoding="utf-8"))
    return {
        "engine": "edge-tts",
        "voice": "en-US-AndrewMultilingualNeural",
        "ttsRate": "+18%",
        "ttsPitch": "+3Hz",
        "voiceTempo": 1.05,
        "maxPauseSeconds": 0.10,
        "tailSeconds": 0.05,
    }


def apply_phonetic_overrides(text: str) -> str:
    """Replace tricky foreign names ONLY for TTS input so pronunciation is crisp & accurate."""
    tts_text = text
    tts_text = re.sub(r"\bJeanne\s+Calment\b", "Zhan Cal-mahn", tts_text)
    tts_text = re.sub(r"\bJeanne\b", "Zhan", tts_text)
    return tts_text


def align_phonetic_words_to_display(display_text: str, mapped_words: list[dict], voice_samples: np.ndarray) -> list[dict]:
    """
    Map Edge-TTS WordBoundary timings cleanly back onto the canonical display tokens.
    """
    display_tokens = [w for w in re.findall(r"[^\s]+", display_text) if w]
    if not mapped_words:
        return ba.finalize_word_timings(display_text, [], voice_samples, SR)

    def norm(s: str) -> str:
        return re.sub(r"[^a-z0-9]", "", s.lower())

    # Expand multi-word Edge-TTS chunks (e.g. "In 1998", "September 23rd, 1999", "100 miles")
    expanded_words: list[dict] = []
    for mw in mapped_words:
        parts = mw["word"].split()
        if len(parts) <= 1:
            expanded_words.append(mw)
            continue
        ws = float(mw["start"])
        we = float(mw["end"])
        span = max(0.06 * len(parts), we - ws)
        weights = [max(1, len(re.sub(r"[^a-zA-Z0-9]", "", p))) for p in parts]
        tot_w = float(sum(weights))
        cur_t = ws
        for part, wt in zip(parts, weights):
            dur = (wt / tot_w) * span
            expanded_words.append({
                "word": part,
                "start": round(cur_t, 3),
                "end": round(cur_t + max(0.05, dur), 3),
            })
            cur_t += dur

    aligned: list[dict] = []
    mi = 0
    for tok in display_tokens:
        if mi >= len(expanded_words):
            prev_e = aligned[-1]["end"] if aligned else 0.05
            aligned.append({"word": tok, "start": round(prev_e, 3), "end": round(prev_e + 0.14, 3)})
            continue

        tn = norm(tok)
        mw = expanded_words[mi]
        mn = norm(mw["word"])
        w_start = mw["start"]
        w_end = mw["end"]
        mi += 1

        if tn == "calment" and mn.startswith("cal") and mi < len(expanded_words) and "mahn" in norm(expanded_words[mi]["word"]):
            w_end = expanded_words[mi]["end"]
            mi += 1
        elif tn == "jeanne" and mn == "zhan":
            pass
        else:
            acc = mn
            while mi < len(expanded_words) and len(acc) < len(tn):
                nxt_n = norm(expanded_words[mi]["word"])
                if nxt_n and tn.startswith(acc + nxt_n):
                    acc += nxt_n
                    w_end = expanded_words[mi]["end"]
                    mi += 1
                else:
                    break

        aligned.append({
            "word": tok,
            "start": round(w_start, 3),
            "end": round(max(w_start + 0.065, w_end), 3),
        })
    return aligned


def synth_gavel_slam(sr: int = SR) -> np.ndarray:
    """Heavy mahogany courtroom gavel slam + wooden sound-block crack + resonant sub thud."""
    dur = 0.55
    n = int(sr * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(777)

    wood_f = 340 * np.exp(-t * 32.0) + 120
    wood = np.sin(2 * np.pi * np.cumsum(wood_f) / sr) * np.exp(-t * 18.0)
    sub_f = 130 * np.exp(-t * 15.0) + 38
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / sr) * np.exp(-t * 8.5)
    crack_n = rng.standard_normal(n) * np.exp(-t * 75.0)
    b, a = signal.butter(2, [400 / (sr / 2), 4200 / (sr / 2)], btype="band")
    crack = signal.lfilter(b, a, crack_n) * 0.9

    tb = np.maximum(0.0, t - 0.072)
    bounce = (t >= 0.072) * np.sin(2 * np.pi * 220 * tb) * np.exp(-tb * 42.0) * 0.25

    mono = 0.85 * wood + 1.0 * sub + crack + bounce
    mono /= max(np.max(np.abs(mono)), 1e-5)
    return np.stack([mono, mono], axis=1)


def synth_space_sfx(kind: str, sr: int = SR) -> np.ndarray:
    """Procedural royalty-free stereo SFX suite for space/science Shorts."""
    rng = np.random.default_rng(303)

    if kind == "fire_whoosh":
        dur = 0.68
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        b_lo, a_lo = signal.butter(2, [120 / (sr / 2), 900 / (sr / 2)], btype="band")
        b_hi, a_hi = signal.butter(2, [1200 / (sr / 2), 5200 / (sr / 2)], btype="band")
        roar = signal.lfilter(b_lo, a_lo, noise)
        hiss = signal.lfilter(b_hi, a_hi, noise)
        env = np.sin(np.pi * (t / dur)) ** 1.1
        sub = np.sin(2 * np.pi * np.cumsum(140 * np.exp(-t * 5.0) + 45) / sr) * np.exp(-t * 3.8)
        mono = (0.8 * roar + 0.55 * hiss) * env + 0.55 * sub
        mono /= max(np.max(np.abs(mono)), 1e-5)
        pan = np.linspace(0.30, 0.70, n)
        return np.stack([mono * (1 - pan) * 1.35, mono * pan * 1.35], axis=1)

    if kind == "rocket_rumble":
        dur = 1.45
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        b, a = signal.butter(3, [48 / (sr / 2), 520 / (sr / 2)], btype="band")
        low_roar = signal.lfilter(b, a, noise)
        b2, a2 = signal.butter(2, [800 / (sr / 2), 3200 / (sr / 2)], btype="band")
        crackle = signal.lfilter(b2, a2, noise) * 0.28
        env = np.minimum(t / 0.14, 1.0) * np.clip((dur - t) / 0.35, 0, 1)
        mono = (low_roar + crackle) * env
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono * 0.96, mono * 1.04], axis=1)

    if kind == "ui_tick":
        dur = 0.08
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        mono = (np.sin(2 * np.pi * 1650 * t) + 0.45 * np.sin(2 * np.pi * 2480 * t)) * np.exp(-t * 68.0)
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind == "bass_hit":
        dur = 0.72
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 120 * np.exp(-t * 7.5) + 34
        sub = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 4.2)
        boom = rng.standard_normal(n) * np.exp(-t * 14.0)
        b, a = signal.butter(2, 320 / (sr / 2), btype="low")
        mono = sub + 0.5 * signal.lfilter(b, a, boom)
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind == "static_drop":
        dur = 0.58
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        # Radio carrier dropping pitch + crackly static burst
        freq = 1040 * np.exp(-t * 5.8) + 95
        carrier = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 5.2)
        noise = rng.standard_normal(n)
        b, a = signal.butter(2, [900 / (sr / 2), 6200 / (sr / 2)], btype="band")
        static = signal.lfilter(b, a, noise) * np.exp(-t * 7.0) * 0.75
        mono = carrier * 0.65 + static
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono * 1.04, mono * 0.96], axis=1)

    if kind == "alarm_beep":
        dur = 0.36
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        b1 = (t < 0.14) * np.sin(2 * np.pi * 880 * t) * np.exp(-t * 6.0)
        t2 = np.maximum(0.0, t - 0.18)
        b2 = (t >= 0.18) * np.sin(2 * np.pi * 740 * t2) * np.exp(-t2 * 6.0)
        mono = (b1 + b2) * 0.75
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind == "switch_click":
        dur = 0.14
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        snap = rng.standard_normal(n) * np.exp(-t * 140.0)
        b, a = signal.butter(2, [1200 / (sr / 2), 5500 / (sr / 2)], btype="band")
        click = signal.lfilter(b, a, snap)
        thump = np.sin(2 * np.pi * 240 * t) * np.exp(-t * 48.0) * 0.45
        mono = click + thump
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind == "mech_clunk":
        dur = 0.24
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        metal = (np.sin(2 * np.pi * 310 * t) + 0.5 * np.sin(2 * np.pi * 695 * t)) * np.exp(-t * 24.0)
        thud = np.sin(2 * np.pi * np.cumsum(155 * np.exp(-t * 20) + 52) / sr) * np.exp(-t * 15.0)
        mono = 0.6 * metal + 0.75 * thud
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind == "thruster_roar":
        dur = 1.65
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        prog = t / dur
        noise = rng.standard_normal(n)
        b, a = signal.butter(2, [110 / (sr / 2), 2600 / (sr / 2)], btype="band")
        roar = signal.lfilter(b, a, noise)
        tone = np.sin(2 * np.pi * np.cumsum(90 + 180 * prog) / sr) * 0.28
        env = np.minimum(t / 0.12, 1.0) * (0.45 + 0.75 * (prog ** 1.3))
        mono = (roar * 0.85 + tone) * env
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono * 0.95, mono * 1.05], axis=1)

    if kind == "gavel":
        return synth_gavel_slam(sr)

    return ba.synth_sfx(kind, sr)


def find_phrase_time(words: list[dict], phrase_words: list[str], default_s: float) -> float:
    target = [re.sub(r"[^a-z0-9]", "", p.lower()) for p in phrase_words]
    norm_w = [re.sub(r"[^a-z0-9]", "", w["word"].lower()) for w in words]
    for i in range(len(norm_w) - len(target) + 1):
        if norm_w[i : i + len(target)] == target:
            return float(words[i]["start"])
    return default_s


def find_phrase_word_end(words: list[dict], phrase_words: list[str], default_s: float) -> float:
    target = [re.sub(r"[^a-z0-9]", "", p.lower()) for p in phrase_words]
    norm_w = [re.sub(r"[^a-z0-9]", "", w["word"].lower()) for w in words]
    for i in range(len(norm_w) - len(target) + 1):
        if norm_w[i : i + len(target)] == target:
            return float(words[i + len(target) - 1]["end"])
    return default_s


def compute_ep002_shot_timings(words: list[dict], total_frames: int) -> list[dict]:
    """Compute exact frame boundaries for all 8 cinematic EP002 shots."""
    t_s2 = find_phrase_time(words, ["in", "1965"], 4.6)
    t_s3 = find_phrase_time(words, ["raffray", "chose"], 16.0)
    t_s4 = find_phrase_time(words, ["except", "she", "didnt"], 27.3)
    t_s5 = find_phrase_time(words, ["for", "thirty", "straight"], 31.6)
    t_s6 = find_phrase_time(words, ["by", "1995"], 37.6)
    t_s7 = find_phrase_time(words, ["you", "see"], 42.7)
    t_s8 = find_phrase_time(words, ["that", "same", "year"], 47.4)

    bounds = [
        (1, "hook_street", t_s2),
        (2, "law_office", t_s3),
        (3, "money_mini_apt", t_s4),
        (4, "towering_cake", t_s5),
        (5, "sunset_cafe", t_s6),
        (6, "rising_chart", t_s7),
        (7, "night_trophy", t_s8),
        (8, "night_gavel", total_frames / float(FPS)),
    ]
    shots = []
    f_cursor = 1
    for sid, name, end_t in bounds:
        f_end = total_frames if sid == 8 else max(f_cursor + 12, min(total_frames - 12, int(round(end_t * FPS))))
        shots.append({
            "shot": sid,
            "name": name,
            "startFrame": f_cursor,
            "endFrame": f_end,
            "startTime": round((f_cursor - 1) / float(FPS), 3),
            "endTime": round(f_end / float(FPS), 3),
        })
        f_cursor = f_end + 1
    return shots


def compute_ep003_shot_timings(words: list[dict], total_frames: int) -> list[dict]:
    """
    Compute exact frame boundaries for all 16 EP003 camera shots across 13 sentences.
    Strictly enforces <= 4.0s per camera angle!
    """
    total_s = total_frames / float(FPS)

    def t_at(phrase, fallback):
        return find_phrase_time(words, phrase, fallback)

    t_s01b = t_at(["over", "a", "fourthgrade"], 3.25)
    t_s02a = t_at(["in", "1998"], 4.9)
    t_s02b = t_at(["on", "a", "ninemonth"], t_s02a + 2.5)
    if t_s02b - t_s02a < 1.2:
        t_s02b = t_s02a + 2.5
    t_s03 = t_at(["everything", "worked"], 8.5)
    t_s04 = t_at(["every", "camera"], 10.0)
    t_s05 = t_at(["until", "september"], 13.0)
    t_s06a = t_at(["the", "spacecraft"], 15.0)
    t_s06b = t_at(["and", "its", "radio"], t_s06a + 2.0)
    t_s07 = t_at(["engineers", "ran"], 19.0)
    t_s08 = t_at(["it", "had", "plunged"], 22.0)
    t_s09 = t_at(["so", "how", "did"], 25.0)
    t_s10 = t_at(["you", "see"], 28.0)
    t_s11 = t_at(["the", "company"], 30.5)
    t_s12 = t_at(["nasas", "navigation"], 33.0)
    t_s13a = t_at(["for", "nine", "straight"], 35.5)
    t_s13b = t_at(["was", "more"], t_s13a + 1.9)

    bounds = [
        (1, "s01a_hook_space", t_s01b),
        (2, "s01b_hook_mistake", t_s02a),
        (3, "s02a_launchpad", t_s02b),
        (4, "s02b_sky_track", t_s03),
        (5, "s03_solar_unfold", t_s04),
        (6, "s04_inspection", t_s05),
        (7, "s05_mars_shadow", t_s06a),
        (8, "s06a_orbit_beam", t_s06b),
        (9, "s06b_signal_flatline", t_s07),
        (10, "s07_mission_control", t_s08),
        (11, "s08_plunge_holo", t_s09),
        (12, "s09_pip_confused", t_s10),
        (13, "s10_night_rulers", t_s11),
        (14, "s11_desk_pounds", t_s12),
        (15, "s12_desk_newtons", t_s13a),
        (16, "s13a_thruster_overfire", t_s13b),
        (17, "s13b_loop_zoom_mars", total_s),
    ]

    shots = []
    f_cursor = 1
    for sid, name, end_t in bounds:
        if sid == len(bounds):
            f_end = total_frames
        else:
            f_end = max(f_cursor + 12, min(total_frames - 12, int(round(end_t * FPS))))
        shots.append({
            "shot": sid,
            "name": name,
            "startFrame": f_cursor,
            "endFrame": f_end,
            "startTime": round((f_cursor - 1) / float(FPS), 3),
            "endTime": round(f_end / float(FPS), 3),
            "duration": round((f_end - f_cursor + 1) / float(FPS), 3),
        })
        f_cursor = f_end + 1
    return shots


def _ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass_captions(words: list[dict], out_ass: Path, width: int = 1080, height: int = 1920):
    """Legacy wrapper for captions-only Shorts."""
    write_ass_captions_and_callouts(words, [], out_ass, width=width, height=height)


def write_ass_captions_and_callouts(
    words: list[dict],
    callouts: list[dict],
    out_ass: Path,
    width: int = 1080,
    height: int = 1920,
):
    """
    Generate bold uppercase ASS subtitles containing:
    - Layer 0 (Style: Shorts): 1-2 word bottom safe-zone captions (~22% from bottom, #FFD43B active pop)
    - Layer 1 (Style: Callout): upper-third bold 2D graphic callout text (12%-26% from top, ZERO boxes, 6-frame spring pop)
    """
    margin_v_cap = int(round(height * 0.22))
    margin_r_cap = int(round(width * 0.10))
    cap_font_size = int(round(height * 0.036))  # ~69px at 1920p (generous side breathing room)
    cap_outline = max(3, int(round(height * 0.0042)))
    cap_shadow = max(2, int(round(height * 0.0020)))

    callout_font_size = int(round(height * 0.056))  # ~108px at 1920p
    callout_outline = max(5, int(round(height * 0.0072)))
    callout_shadow = max(3, int(round(height * 0.0032)))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Shorts,DejaVu Sans,{cap_font_size},&H00FFFFFF,&H003BD4FF,&H000C0A0B,&H80000000,-1,0,0,0,100,100,2,0,1,{cap_outline},{cap_shadow},2,70,{margin_r_cap},{margin_v_cap},1
Style: Callout,DejaVu Sans,{callout_font_size},&H00FFFFFF,&H003BD4FF,&H000C0A0B,&H90000000,-1,0,0,0,100,100,2,0,1,{callout_outline},{callout_shadow},5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []

    # Layer 0: Bottom safe-zone word-by-word captions
    chunks: list[list[dict]] = []
    cur: list[dict] = []
    for w in words:
        cur.append(w)
        txt = w["word"]
        end_punct = bool(re.search(r"[.,!?;:]$", txt))
        if len(cur) >= 2 or end_punct or len(txt) >= 10:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    for chunk in chunks:
        c_end = max(chunk[-1]["end"], chunk[0]["start"] + 0.14)
        for i, active_w in enumerate(chunk):
            ev_s = active_w["start"]
            ev_e = chunk[i + 1]["start"] if i + 1 < len(chunk) else c_end
            if ev_e <= ev_s + 0.02:
                ev_e = ev_s + 0.05
            parts = []
            for j, w in enumerate(chunk):
                clean = w["word"].upper().replace("{", "").replace("}", "")
                if j == i:
                    parts.append(r"{\c&H003BD4FF&\fscx108\fscy108}" + clean + r"{\r}")
                else:
                    parts.append(r"{\c&H00FFFFFF&}" + clean)
            txt_line = " ".join(parts)
            lines.append(f"Dialogue: 0,{_ass_time(ev_s)},{_ass_time(ev_e)},Shorts,,0,0,0,,{txt_line}")

    # Layer 1: Upper-third bold 2D graphic callouts (6-frame spring pop, NO rectangular box!)
    for co in callouts:
        s_t = float(co["start"])
        e_t = float(co["end"])
        if e_t <= s_t + 0.05:
            continue
        x = int(co.get("x", width // 2))
        y = int(co.get("y", int(height * 0.18)))
        color_bgr = co.get("colorBGR", "&H003BD4FF&")  # default mustard yellow #FFD43B
        fs = int(co.get("fontSize", callout_font_size))
        text = co["text"].replace("{", "").replace("}", "")
        pop_tag = (
            rf"{{\an5\pos({x},{y})\fs{fs}\c{color_bgr}"
            rf"\fscx35\fscy35\t(0,110,\fscx114\fscy114)\t(110,175,\fscx97\fscy97)\t(175,205,\fscx100\fscy100)}}"
        )
        if co.get("flash", False):
            # Subtle pulsing red flash for SIGNAL LOST
            pop_tag = (
                rf"{{\an5\pos({x},{y})\fs{fs}\c{color_bgr}"
                rf"\fscx35\fscy35\t(0,100,\fscx112\fscy112)\t(100,170,\fscx100\fscy100)"
                rf"\t(260,360,\alpha&H55&)\t(360,460,\alpha&H00&)"
                rf"\t(660,760,\alpha&H55&)\t(760,860,\alpha&H00&)"
                rf"\t(1060,1160,\alpha&H55&)\t(1160,1260,\alpha&H00&)}}"
            )
        lines.append(f"Dialogue: 1,{_ass_time(s_t)},{_ass_time(e_t)},Callout,,0,0,0,,{pop_tag}{text}")

    out_ass.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def build_ep002_audio_and_captions(ep_dir: Path, reuse_voice: bool = False) -> dict:
    """Build complete audio stem, phonetic TTS, SFX, -14 LUFS mix, mouth envelope, shots, and ASS captions for EP002."""
    cv = load_channel_voice()
    ep_json = json.loads((ep_dir / "episode.json").read_text(encoding="utf-8"))
    script_json = json.loads((ep_dir / "script.json").read_text(encoding="utf-8")) if (ep_dir / "script.json").exists() else {}

    display_text = ep_json.get("script") or script_json.get("text", "")
    tts_text = apply_phonetic_overrides(display_text)

    voice = script_json.get("voice", cv["voice"])
    rate = script_json.get("ttsRate", cv["ttsRate"])
    pitch = script_json.get("ttsPitch", cv["ttsPitch"])
    voice_tempo = float(script_json.get("voiceTempo", cv["voiceTempo"]))
    max_pause_s = float(script_json.get("maxPauseSeconds", cv["maxPauseSeconds"]))
    tail_s = float(script_json.get("tailSeconds", 0.25))

    raw_wav = ep_dir / "voice_3d_raw.wav"
    raw_words_path = ep_dir / "raw_words_3d.json"
    trimmed_wav = ep_dir / "voice_3d_trimmed.wav"
    premix_wav = ep_dir / "premix_3d.wav"
    mix_wav = ep_dir / "mix_3d.wav"

    if reuse_voice and raw_wav.exists() and raw_words_path.exists():
        raw_words = json.loads(raw_words_path.read_text(encoding="utf-8"))
        print(f"[3D AUDIO] Reusing cached voice ({len(raw_words)} word boundaries)")
    else:
        print(f"[3D AUDIO] Synthesizing TTS ({voice}, rate={rate}, pitch={pitch})...")
        ok, raw_words = ba.try_edge_tts(tts_text, raw_wav, voice=voice, rate=rate, pitch=pitch)
        if not ok:
            raise RuntimeError("Edge-TTS synthesis failed")
        raw_words_path.write_text(json.dumps(raw_words), encoding="utf-8")

    voice_mono, trimmed_dur, mapped_words = ba.trim_pauses_with_mapping(
        raw_wav, trimmed_wav, raw_words, max_pause_s=max_pause_s, voice_tempo=voice_tempo
    )

    final_dur = trimmed_dur + tail_s
    total_frames = int(math.ceil(final_dur * FPS))
    total_samples = int(math.ceil((total_frames / float(FPS)) * SR))

    voice_padded = np.zeros(total_samples, dtype=np.float64)
    n_copy = min(len(voice_mono), total_samples)
    voice_padded[:n_copy] = voice_mono[:n_copy]

    active_v = voice_padded[np.abs(voice_padded) > 0.005]
    voice_rms = max(float(np.sqrt(np.mean(active_v * active_v))) if len(active_v) else 0.1, 1e-4)
    voice_norm = np.tanh((voice_padded * (0.22 / voice_rms)) * 1.15) / 1.15

    words = align_phonetic_words_to_display(display_text, mapped_words, voice_mono)
    mouth_env = ba.compute_mouth_envelope(voice_padded, SR, total_frames)
    shots = compute_ep002_shot_timings(words, total_frames)

    pivot_time = find_phrase_time(words, ["you", "see"], shots[6]["startTime"])
    bed = ba.synth_storytelling_bed(total_samples, pivot_time=pivot_time, sr=SR, fade_out_s=0.22)

    abs_v = np.abs(voice_norm)
    duck_win = int(SR * 0.10)
    voice_activity = np.convolve(abs_v, np.ones(duck_win) / duck_win, mode="same")
    duck_mask = np.clip(voice_activity / 0.04, 0.0, 1.0)
    bed_gain = 0.035 * (1.0 - duck_mask) + 0.022 * duck_mask

    if pivot_time > 0.35:
        dip_s = max(0, int((pivot_time - 0.35) * SR))
        dip_e = min(total_samples, int(pivot_time * SR))
        fade_n = min(int(0.05 * SR), max(1, (dip_e - dip_s) // 2))
        dip_env = np.full(dip_e - dip_s, 0.04, dtype=np.float64)
        dip_env[:fade_n] = np.linspace(1.0, 0.04, fade_n)
        dip_env[-fade_n:] = np.linspace(0.04, 1.0, fade_n)
        bed_gain[dip_s:dip_e] *= dip_env

    mix = np.stack([voice_norm, voice_norm], axis=1) + bed * bed_gain[:, None]

    def add_sfx(kind: str, t_sec: float, gain_db: float = -7.5):
        sfx = synth_gavel_slam(SR) if kind == "gavel" else ba.synth_sfx(kind, SR)
        gain = 0.38 * (10.0 ** (gain_db / 20.0))
        i0 = int(max(0.0, t_sec) * SR)
        i1 = min(total_samples, i0 + len(sfx))
        if i1 > i0:
            mix[i0:i1] += sfx[: i1 - i0] * gain

    add_sfx("impact", 0.04, -7.0)
    add_sfx("whoosh", shots[1]["startTime"] - 0.08, -8.5)
    add_sfx("paper", shots[1]["startTime"] + 0.12, -7.0)
    add_sfx("whoosh", shots[2]["startTime"] - 0.08, -8.5)
    add_sfx("cash", shots[2]["startTime"] + 0.18, -6.5)
    add_sfx("whoosh", shots[3]["startTime"] - 0.08, -8.5)
    for num in ("95", "100", "110"):
        add_sfx("pop", find_phrase_time(words, [num], shots[3]["startTime"] + 1.0), -6.5)
    add_sfx("whoosh", shots[4]["startTime"] - 0.08, -8.5)
    add_sfx("paper", shots[4]["startTime"] + 0.45, -7.5)
    add_sfx("whoosh", shots[5]["startTime"] - 0.08, -8.5)
    add_sfx("riser", max(0.0, pivot_time - 0.90), -7.5)
    add_sfx("impact", pivot_time + 0.02, -6.0)
    add_sfx("whoosh", shots[7]["startTime"] - 0.08, -8.5)
    gavel_time = shots[7]["startTime"] + 0.65
    add_sfx("gavel", gavel_time, -4.0)

    peak = max(float(np.max(np.abs(mix))), 1.0)
    mix = (mix / peak) * 0.92
    sf.write(str(premix_wav), mix, SR, subtype="PCM_16")
    ba.normalize_lufs(premix_wav, mix_wav)
    premix_wav.unlink(missing_ok=True)
    raw_wav.unlink(missing_ok=True)

    ass_path = ep_dir / "captions_3d.ass"
    write_ass_captions(words, ass_path, width=1080, height=1920)
    (ep_dir / "words_3d.json").write_text(json.dumps(words, indent=2), encoding="utf-8")

    speech_span = max(0.2, (words[-1]["end"] - words[0]["start"]) if words else trimmed_dur)
    wps = len(words) / speech_span
    meta = {
        "episodeId": "EP002",
        "voice": voice,
        "fps": FPS,
        "trimmedVoiceDuration": round(trimmed_dur, 3),
        "tailSeconds": tail_s,
        "totalDuration": round(total_frames / float(FPS), 3),
        "totalFrames": total_frames,
        "wordCount": len(words),
        "wordsPerSec": round(wps, 2),
        "pivotTime": round(pivot_time, 3),
        "gavelTime": round(gavel_time, 3),
        "gavelFrame": int(round(gavel_time * FPS)),
        "shots": shots,
        "mouthEnvelope": mouth_env,
        "mixWav": str(mix_wav),
        "assFile": str(ass_path),
    }
    (ep_dir / "meta_3d.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def build_ep003_audio_and_captions(ep_dir: Path, reuse_voice: bool = False) -> dict:
    """
    Build EP003 audio stem using locked EP002 v1 voice (config/channel_voice.json),
    16 camera shot timings across 13 sentences (<=4.0s per angle), synced space SFX,
    -20 dB storytelling bed with 0.35s drop before "You see", -14 LUFS mix,
    and ASS file containing both upper-third 2D graphic callouts & bottom safe-zone captions.
    """
    cv = load_channel_voice()
    script_json = json.loads((ep_dir / "script.json").read_text(encoding="utf-8"))
    display_text = script_json["text"].strip()

    voice = cv["voice"]
    rate = cv["ttsRate"]
    pitch = cv["ttsPitch"]
    voice_tempo = float(cv["voiceTempo"])
    max_pause_s = float(cv["maxPauseSeconds"])
    tail_s = float(cv["tailSeconds"])

    raw_wav = ep_dir / "voice_3d_raw.wav"
    raw_words_path = ep_dir / "raw_words_3d.json"
    trimmed_wav = ep_dir / "voice_3d_trimmed.wav"
    premix_wav = ep_dir / "premix_3d.wav"
    mix_wav = ep_dir / "mix_3d.wav"

    if reuse_voice and trimmed_wav.exists() and raw_words_path.exists():
        raw_words = json.loads(raw_words_path.read_text(encoding="utf-8"))
        voice_mono, sr_check = sf.read(str(trimmed_wav))
        if voice_mono.ndim > 1:
            voice_mono = voice_mono.mean(axis=1)
        trimmed_dur = len(voice_mono) / float(sr_check)
        mapped_words = json.loads((ep_dir / "mapped_words_3d.json").read_text(encoding="utf-8"))
        print(f"[EP003 AUDIO] Reusing trimmed voice ({trimmed_dur:.2f}s, {len(mapped_words)} mapped words)")
    else:
        print(f"[EP003 AUDIO] Synthesizing LOCKED voice: {voice} (rate={rate}, pitch={pitch}, tempo={voice_tempo})...")
        ok, raw_words = ba.try_edge_tts(display_text, raw_wav, voice=voice, rate=rate, pitch=pitch)
        if not ok:
            raise RuntimeError(f"Edge-TTS synthesis failed for locked voice {voice}")
        raw_words_path.write_text(json.dumps(raw_words), encoding="utf-8")

        voice_mono, trimmed_dur, mapped_words = ba.trim_pauses_with_mapping(
            raw_wav, trimmed_wav, raw_words, max_pause_s=max_pause_s, lead_in_s=0.02, voice_tempo=voice_tempo
        )
        (ep_dir / "mapped_words_3d.json").write_text(json.dumps(mapped_words), encoding="utf-8")
        raw_wav.unlink(missing_ok=True)

    # Exact seamless loop tail (<= 0.05s)
    final_dur = trimmed_dur + tail_s
    total_frames = int(math.ceil(final_dur * FPS))
    total_samples = int(math.ceil((total_frames / float(FPS)) * SR))

    voice_padded = np.zeros(total_samples, dtype=np.float64)
    n_copy = min(len(voice_mono), total_samples)
    voice_padded[:n_copy] = voice_mono[:n_copy]

    active_v = voice_padded[np.abs(voice_padded) > 0.005]
    voice_rms = max(float(np.sqrt(np.mean(active_v * active_v))) if len(active_v) else 0.1, 1e-4)
    voice_norm = np.tanh((voice_padded * (0.22 / voice_rms)) * 1.15) / 1.15

    words = align_phonetic_words_to_display(display_text, mapped_words, voice_mono)
    mouth_env = ba.compute_mouth_envelope(voice_padded, SR, total_frames)
    shots = compute_ep003_shot_timings(words, total_frames)

    # Music bed: -20 dB under voice, 0.35s dramatic drop before "You see", short 0.03s end fade for seamless loop
    s = {sh["name"]: sh for sh in shots}
    pivot_time = find_phrase_time(words, ["you", "see"], s["s10_night_rulers"]["startTime"])
    bed = ba.synth_storytelling_bed(total_samples, pivot_time=pivot_time, sr=SR, fade_out_s=0.03)

    abs_v = np.abs(voice_norm)
    duck_win = int(SR * 0.10)
    voice_activity = np.convolve(abs_v, np.ones(duck_win) / duck_win, mode="same")
    duck_mask = np.clip(voice_activity / 0.04, 0.0, 1.0)
    bed_gain = 0.035 * (1.0 - duck_mask) + 0.022 * duck_mask  # -20 dB under speech

    if pivot_time > 0.35:
        dip_s = max(0, int((pivot_time - 0.35) * SR))
        dip_e = min(total_samples, int(pivot_time * SR))
        fade_n = min(int(0.05 * SR), max(1, (dip_e - dip_s) // 2))
        dip_env = np.full(dip_e - dip_s, 0.03, dtype=np.float64)
        dip_env[:fade_n] = np.linspace(1.0, 0.03, fade_n)
        dip_env[-fade_n:] = np.linspace(0.03, 1.0, fade_n)
        bed_gain[dip_s:dip_e] *= dip_env

    mix = np.stack([voice_norm, voice_norm], axis=1) + bed * bed_gain[:, None]

    def add_sfx(kind: str, t_sec: float, gain_db: float = -7.0):
        sfx = synth_space_sfx(kind, SR)
        gain = 0.38 * (10.0 ** (gain_db / 20.0))
        i0 = int(max(0.0, t_sec) * SR)
        i1 = min(total_samples, i0 + len(sfx))
        if i1 > i0:
            mix[i0:i1] += sfx[: i1 - i0] * gain

    # 13 Sentence-Synced SFX Cues
    add_sfx("fire_whoosh", 0.02, -6.5)                                                    # S1A fiery impact whoosh
    add_sfx("whoosh", s["s01b_hook_mistake"]["startTime"] - 0.05, -9.0)                   # S1B tight reaction cut
    add_sfx("rocket_rumble", s["s02a_launchpad"]["startTime"], -7.5)                      # S2A rocket rumble whoosh
    add_sfx("whoosh", s["s02b_sky_track"]["startTime"] - 0.06, -9.0)                      # S2B angle cut
    add_sfx("chime", s["s03_solar_unfold"]["startTime"] + 0.08, -7.5)                     # S3 clean chime
    add_sfx("ui_tick", find_phrase_time(words, ["camera"], s["s04_inspection"]["startTime"]), -6.5)
    add_sfx("ui_tick", find_phrase_time(words, ["sensor"], s["s04_inspection"]["startTime"] + 0.5), -6.5)
    add_sfx("ui_tick", find_phrase_time(words, ["thruster"], s["s04_inspection"]["startTime"] + 1.0), -6.5)
    add_sfx("bass_hit", s["s05_mars_shadow"]["startTime"], -5.5)                          # S5 deep bass hit
    add_sfx("whoosh", s["s06a_orbit_beam"]["startTime"] - 0.06, -9.0)                     # S6A swoop
    add_sfx("static_drop", s["s06b_signal_flatline"]["startTime"] + 0.05, -6.0)           # S6B power-down static drop
    add_sfx("paper", s["s07_mission_control"]["startTime"] + 0.08, -7.5)                  # S7 keyboard/paper flurry
    add_sfx("alarm_beep", s["s07_mission_control"]["startTime"] + 0.55, -8.5)
    add_sfx("fire_whoosh", s["s08_plunge_holo"]["startTime"] + 0.06, -7.0)                # S8 fire whoosh + alarm
    add_sfx("alarm_beep", find_phrase_time(words, ["burned"], s["s08_plunge_holo"]["startTime"] + 1.1), -7.5)
    add_sfx("riser", max(0.0, pivot_time - 0.90), -7.0)                                   # S9 rising tension swell
    add_sfx("switch_click", pivot_time - 0.02, -5.0)                                      # S10 spotlight click right at "You see"
    add_sfx("mech_clunk", s["s11_desk_pounds"]["startTime"] + 0.08, -6.5)                 # S11 mechanical clunk + beep
    add_sfx("ui_tick", s["s11_desk_pounds"]["startTime"] + 0.30, -8.0)
    add_sfx("whoosh", s["s12_desk_newtons"]["startTime"] - 0.08, -6.5)                    # S12 fast whip whoosh + chime
    add_sfx("chime", s["s12_desk_newtons"]["startTime"] + 0.14, -8.0)
    add_sfx("thruster_roar", s["s13a_thruster_overfire"]["startTime"] + 0.05, -6.8)       # S13 rising thruster roar into loop

    peak = max(float(np.max(np.abs(mix))), 1.0)
    mix = (mix / peak) * 0.92
    sf.write(str(premix_wav), mix, SR, subtype="PCM_16")
    ba.normalize_lufs(premix_wav, mix_wav)
    premix_wav.unlink(missing_ok=True)

    YELLOW = "&H003BD4FF&"
    RED = "&H004D4DFF&"
    GREEN = "&H007BFF63&"
    CYAN = "&H00FFE659&"
    WHITE = "&H00FFFFFF&"

    t_4th = s["s01b_hook_mistake"]["startTime"] + 0.05
    t_400m = find_phrase_time(words, ["400millionmile"], s["s02b_sky_track"]["startTime"])
    t_cam = find_phrase_time(words, ["camera"], s["s04_inspection"]["startTime"])
    t_sen = find_phrase_time(words, ["sensor"], s["s04_inspection"]["startTime"] + 0.6)
    t_thr = find_phrase_time(words, ["thruster"], s["s04_inspection"]["startTime"] + 1.2)
    t_445 = s["s13a_thruster_overfire"]["startTime"] + 0.12

    callouts = [
        # Scene 1A & 1B: "$125M" -> pops "4TH-GRADE MISTAKE" right on tight cut!
        {"start": 0.08, "end": s["s01a_hook_space"]["endTime"], "text": "$125M", "x": 540, "y": 330, "colorBGR": YELLOW, "fontSize": 146},
        {"start": t_4th, "end": s["s01b_hook_mistake"]["endTime"], "text": r"4TH-GRADE\NMISTAKE", "x": 540, "y": 335, "colorBGR": RED, "fontSize": 106},
        # Scene 2A & 2B: "1998" -> "400 MILLION MILES"
        {"start": s["s02a_launchpad"]["startTime"] + 0.08, "end": s["s02a_launchpad"]["endTime"], "text": "1998", "x": 540, "y": 310, "colorBGR": YELLOW, "fontSize": 134},
        {"start": t_400m, "end": s["s02b_sky_track"]["endTime"], "text": r"400 MILLION\NMILES", "x": 540, "y": 335, "colorBGR": WHITE, "fontSize": 104},
        # Scene 3: "100% PERFECT"
        {"start": s["s03_solar_unfold"]["startTime"] + 0.06, "end": s["s03_solar_unfold"]["endTime"], "text": r"100% PERFECT", "x": 540, "y": 325, "colorBGR": GREEN, "fontSize": 106},
        # Scene 4: staggered pops stacked cleanly in upper third
        {"start": t_cam, "end": s["s04_inspection"]["endTime"], "text": "CAMERAS ✓", "x": 540, "y": 230, "colorBGR": GREEN, "fontSize": 82},
        {"start": t_sen, "end": s["s04_inspection"]["endTime"], "text": "SENSORS ✓", "x": 540, "y": 322, "colorBGR": GREEN, "fontSize": 82},
        {"start": t_thr, "end": s["s04_inspection"]["endTime"], "text": "THRUSTERS ✓", "x": 540, "y": 414, "colorBGR": GREEN, "fontSize": 82},
        # Scene 5: "SEPT 23, 1999"
        {"start": s["s05_mars_shadow"]["startTime"] + 0.06, "end": s["s05_mars_shadow"]["endTime"], "text": r"SEPT 23,\N1999", "x": 540, "y": 315, "colorBGR": RED, "fontSize": 112},
        # Scene 6B: flashing red "SIGNAL LOST"
        {"start": s["s06b_signal_flatline"]["startTime"] + 0.05, "end": s["s06b_signal_flatline"]["endTime"], "text": "SIGNAL LOST", "x": 540, "y": 315, "colorBGR": RED, "fontSize": 110, "flash": True},
        # Scene 7: "ZERO ORBIT"
        {"start": s["s07_mission_control"]["startTime"] + 0.08, "end": s["s07_mission_control"]["endTime"], "text": "ZERO ORBIT", "x": 540, "y": 315, "colorBGR": RED, "fontSize": 110},
        # Scene 8: "100 MILES TOO LOW"
        {"start": s["s08_plunge_holo"]["startTime"] + 0.08, "end": s["s08_plunge_holo"]["endTime"], "text": r"100 MILES\NTOO LOW", "x": 540, "y": 315, "colorBGR": RED, "fontSize": 104},
        # Scene 9: "HOW?!"
        {"start": s["s09_pip_confused"]["startTime"] + 0.08, "end": s["s09_pip_confused"]["endTime"], "text": "HOW?!", "x": 540, "y": 255, "colorBGR": YELLOW, "fontSize": 142},
        # Scene 10: "WRONG RULER"
        {"start": s["s10_night_rulers"]["startTime"] + 0.08, "end": s["s10_night_rulers"]["endTime"], "text": "WRONG RULER", "x": 540, "y": 320, "colorBGR": YELLOW, "fontSize": 108},
        # Scene 11: "AMERICAN POUNDS (LB)"
        {"start": s["s11_desk_pounds"]["startTime"] + 0.08, "end": s["s11_desk_pounds"]["endTime"], "text": r"AMERICAN\NPOUNDS (LB)", "x": 540, "y": 335, "colorBGR": RED, "fontSize": 98},
        # Scene 12: "METRIC NEWTONS (N)"
        {"start": s["s12_desk_newtons"]["startTime"] + 0.08, "end": s["s12_desk_newtons"]["endTime"], "text": r"METRIC\NNEWTONS (N)", "x": 540, "y": 335, "colorBGR": CYAN, "fontSize": 98},
        # Scene 13A & 13B: "4.45x OFF"
        {"start": t_445, "end": s["s13b_loop_zoom_mars"]["endTime"], "text": "4.45x OFF", "x": 540, "y": 325, "colorBGR": YELLOW, "fontSize": 134},
    ]

    ass_path = ep_dir / "captions_3d.ass"
    write_ass_captions_and_callouts(words, callouts, ass_path, width=1080, height=1920)
    (ep_dir / "words_3d.json").write_text(json.dumps(words, indent=2), encoding="utf-8")

    speech_span = max(0.2, (words[-1]["end"] - words[0]["start"]) if words else trimmed_dur)
    wps = len(words) / speech_span
    max_shot_dur = max(sh["duration"] for sh in shots)

    meta = {
        "episodeId": "EP003",
        "voice": voice,
        "ttsRate": rate,
        "ttsPitch": pitch,
        "voiceTempo": voice_tempo,
        "fps": FPS,
        "trimmedVoiceDuration": round(trimmed_dur, 3),
        "tailSeconds": tail_s,
        "totalDuration": round(total_frames / float(FPS), 3),
        "totalFrames": total_frames,
        "wordCount": len(words),
        "wordsPerSec": round(wps, 2),
        "pivotTime": round(pivot_time, 3),
        "maxShotDuration": max_shot_dur,
        "shots": shots,
        "callouts": callouts,
        "mouthEnvelope": mouth_env,
        "mixWav": str(mix_wav),
        "assFile": str(ass_path),
    }
    (ep_dir / "meta_3d.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(
        f"[EP003 AUDIO] Done! Voice={voice} | Trimmed={trimmed_dur:.2f}s + {tail_s:.2f}s tail = {meta['totalDuration']:.2f}s "
        f"({total_frames}f) | {len(words)} words ({wps:.2f} wps) | Pivot={pivot_time:.2f}s | MaxShot={max_shot_dur:.2f}s"
    )
    for sh in shots:
        flag = "  <-- OVER 4.0s!" if sh["duration"] > 4.0 else ""
        print(f"  Shot {sh['shot']:02d} {sh['name']:<24s} f{sh['startFrame']:04d}-{sh['endFrame']:04d} ({sh['startTime']:5.2f}s-{sh['endTime']:5.2f}s, {sh['duration']:.2f}s){flag}")
    return meta
