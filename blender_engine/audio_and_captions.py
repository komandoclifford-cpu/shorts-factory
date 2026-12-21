"""
Audio, Phonetic TTS Fix, Synced Procedural SFX, -14 LUFS Mix & ASS Captions for True-3D Shorts.
Reuses proven audio DSP from scripts/build_audio.py while adding:
- Phonetic pronunciation override ONLY for TTS (e.g. "Jeanne Calment" -> "Zhan Cal-mahn"),
  keeping words.json and burned captions strictly spelled "JEANNE CALMENT"!
- Exact 8-shot boundary discovery from spoken trigger phrases
- Sharp 0.35s music drop right before "You see"
- Crisp bold uppercase 1-2 word ASS captions at ~23% from bottom (safe zone),
  active spoken word highlighted in #FFD43B with thick #0B0A0C outline.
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


def apply_phonetic_overrides(text: str) -> str:
    """Replace tricky French names ONLY for TTS input so pronunciation is crisp & accurate."""
    tts_text = text
    tts_text = re.sub(r"\bJeanne\s+Calment\b", "Zhan Cal-mahn", tts_text)
    tts_text = re.sub(r"\bJeanne\b", "Zhan", tts_text)
    return tts_text


def align_phonetic_words_to_display(display_text: str, mapped_words: list[dict], voice_samples: np.ndarray) -> list[dict]:
    """
    Map Edge-TTS WordBoundary timings (generated from phonetic TTS text like "Zhan Cal-mahn")
    cleanly back onto the canonical display tokens ("Jeanne Calment").
    """
    display_tokens = [w for w in re.findall(r"[^\s]+", display_text) if w]
    if not mapped_words:
        return ba.finalize_word_timings(display_text, [], voice_samples, SR)

    def norm(s: str) -> str:
        return re.sub(r"[^a-z0-9]", "", s.lower())

    aligned: list[dict] = []
    mi = 0
    for tok in display_tokens:
        if mi >= len(mapped_words):
            prev_e = aligned[-1]["end"] if aligned else 0.05
            aligned.append({"word": tok, "start": round(prev_e, 3), "end": round(prev_e + 0.14, 3)})
            continue

        tn = norm(tok)
        mw = mapped_words[mi]
        mn = norm(mw["word"])
        w_start = mw["start"]
        w_end = mw["end"]
        mi += 1

        # Handle phonetic substitution: "Calment" <- "Cal-mahn" (may arrive as "Cal" + "mahn")
        if tn == "calment" and mn.startswith("cal") and mi < len(mapped_words) and "mahn" in norm(mapped_words[mi]["word"]):
            w_end = mapped_words[mi]["end"]
            mi += 1
        elif tn == "jeanne" and mn == "zhan":
            pass  # exact 1-to-1 phonetic swap
        else:
            # Standard sub-token merge (hyphenated numbers, etc.)
            acc = mn
            while mi < len(mapped_words) and len(acc) < len(tn) and tn.startswith(acc + norm(mapped_words[mi]["word"])):
                acc += norm(mapped_words[mi]["word"])
                w_end = mapped_words[mi]["end"]
                mi += 1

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

    # Sharp hardwood knock + low room thump
    wood_f = 340 * np.exp(-t * 32.0) + 120
    wood = np.sin(2 * np.pi * np.cumsum(wood_f) / sr) * np.exp(-t * 18.0)
    sub_f = 130 * np.exp(-t * 15.0) + 38
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / sr) * np.exp(-t * 8.5)
    crack_n = rng.standard_normal(n) * np.exp(-t * 75.0)
    b, a = signal.butter(2, [400 / (sr / 2), 4200 / (sr / 2)], btype="band")
    crack = signal.lfilter(b, a, crack_n) * 0.9

    # Tiny secondary bounce at 72ms
    tb = np.maximum(0.0, t - 0.072)
    bounce = (t >= 0.072) * np.sin(2 * np.pi * 220 * tb) * np.exp(-tb * 42.0) * 0.25

    mono = 0.85 * wood + 1.0 * sub + crack + bounce
    mono /= max(np.max(np.abs(mono)), 1e-5)
    return np.stack([mono, mono], axis=1)


def find_phrase_time(words: list[dict], phrase_words: list[str], default_s: float) -> float:
    target = [re.sub(r"[^a-z0-9]", "", p.lower()) for p in phrase_words]
    norm_w = [re.sub(r"[^a-z0-9]", "", w["word"].lower()) for w in words]
    for i in range(len(norm_w) - len(target) + 1):
        if norm_w[i : i + len(target)] == target:
            return float(words[i]["start"])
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


def _ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass_captions(words: list[dict], out_ass: Path, width: int = 1080, height: int = 1920):
    """
    Generate bold uppercase 1-2 word Shorts captions centered ~23% from bottom (MarginV=440 at 1920p).
    Active spoken word highlighted in bright mustard-yellow #FFD43B (ASS BGR: &H003BD4FF&),
    other word crisp white &H00FFFFFF&, thick #0B0A0C outline (&H000C0A0B&).
    """
    margin_v = int(round(height * 0.23))
    font_size = int(round(height * 0.044))  # ~84px at 1920p
    outline_px = max(3, int(round(height * 0.0042)))
    shadow_px = max(2, int(round(height * 0.0022)))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Shorts,DejaVu Sans,{font_size},&H00FFFFFF,&H003BD4FF,&H000C0A0B,&H80000000,-1,0,0,0,100,100,2,0,1,{outline_px},{shadow_px},2,60,120,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # Group into punchy 1-2 word chunks (break cleanly after punctuation)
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

    lines = []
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

    out_ass.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def build_ep002_audio_and_captions(ep_dir: Path, reuse_voice: bool = False) -> dict:
    """Build complete audio stem, phonetic TTS, SFX, -14 LUFS mix, mouth envelope, shots, and ASS captions."""
    ep_json = json.loads((ep_dir / "episode.json").read_text(encoding="utf-8"))
    script_json = json.loads((ep_dir / "script.json").read_text(encoding="utf-8")) if (ep_dir / "script.json").exists() else {}

    display_text = ep_json.get("script") or script_json.get("text", "")
    tts_text = apply_phonetic_overrides(display_text)

    voice = "en-US-BrianNeural"
    rate = script_json.get("ttsRate", "+18%")
    pitch = script_json.get("ttsPitch", "+3Hz")
    voice_tempo = float(script_json.get("voiceTempo", 1.05))
    max_pause_s = float(script_json.get("maxPauseSeconds", 0.12))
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
        print(f"[3D AUDIO] Synthesizing TTS with phonetic fix (Zhan Cal-mahn)...")
        ok, raw_words = ba.try_edge_tts(tts_text, raw_wav, voice=voice, rate=rate, pitch=pitch)
        if not ok:
            raise RuntimeError("Edge-TTS synthesis failed")
        raw_words_path.write_text(json.dumps(raw_words), encoding="utf-8")

    # Trim dead air aggressively (> 0.12s) while keeping exact timestamp map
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
    bed = ba.synth_storytelling_bed(total_samples, pivot_time=pivot_time, sr=SR)

    abs_v = np.abs(voice_norm)
    duck_win = int(SR * 0.10)
    voice_activity = np.convolve(abs_v, np.ones(duck_win) / duck_win, mode="same")
    duck_mask = np.clip(voice_activity / 0.04, 0.0, 1.0)
    bed_gain = 0.035 * (1.0 - duck_mask) + 0.022 * duck_mask  # -20 dB under speech

    # Sharp 0.35s dramatic music drop right before "You see..."
    if pivot_time > 0.35:
        dip_s = max(0, int((pivot_time - 0.35) * SR))
        dip_e = min(total_samples, int(pivot_time * SR))
        fade_n = min(int(0.05 * SR), max(1, (dip_e - dip_s) // 2))
        dip_env = np.full(dip_e - dip_s, 0.04, dtype=np.float64)
        dip_env[:fade_n] = np.linspace(1.0, 0.04, fade_n)
        dip_env[-fade_n:] = np.linspace(0.04, 1.0, fade_n)
        bed_gain[dip_s:dip_e] *= dip_env

    mix = np.stack([voice_norm, voice_norm], axis=1) + bed * bed_gain[:, None]

    # Synced SFX cues across all 8 shots!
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
    # Candle pops at "95", "100", "110"
    for num in ("95", "100", "110"):
        add_sfx("pop", find_phrase_time(words, [num], shots[3]["startTime"] + 1.0), -6.5)
    add_sfx("whoosh", shots[4]["startTime"] - 0.08, -8.5)
    add_sfx("paper", shots[4]["startTime"] + 0.45, -7.5)
    add_sfx("whoosh", shots[5]["startTime"] - 0.08, -8.5)
    add_sfx("riser", max(0.0, pivot_time - 0.90), -7.5)
    add_sfx("impact", pivot_time + 0.02, -6.0)
    add_sfx("whoosh", shots[7]["startTime"] - 0.08, -8.5)
    # Gavel slam right at Shot 8 opening impact beat
    gavel_time = shots[7]["startTime"] + 0.65
    add_sfx("gavel", gavel_time, -4.0)

    peak = max(float(np.max(np.abs(mix))), 1.0)
    mix = (mix / peak) * 0.92
    sf.write(str(premix_wav), mix, SR, subtype="PCM_16")
    ba.normalize_lufs(premix_wav, mix_wav)
    premix_wav.unlink(missing_ok=True)
    raw_wav.unlink(missing_ok=True)

    # Save ASS captions + meta payload
    ass_path = ep_dir / "captions_3d.ass"
    write_ass_captions(words, ass_path, width=1080, height=1920)
    (ep_dir / "words_3d.json").write_text(json.dumps(words, indent=2), encoding="utf-8")

    speech_span = max(0.2, (words[-1]["end"] - words[0]["start"]) if words else trimmed_dur)
    wps = len(words) / speech_span
    meta = {
        "episodeId": "EP002",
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
    print(
        f"[3D AUDIO] Done! Trimmed={trimmed_dur:.2f}s + {tail_s:.2f}s tail = {meta['totalDuration']:.2f}s "
        f"({total_frames}f) | {len(words)} words ({wps:.2f} wps) | Pivot={pivot_time:.2f}s | Gavel={gavel_time:.2f}s"
    )
    return meta
