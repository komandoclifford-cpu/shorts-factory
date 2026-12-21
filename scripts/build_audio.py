#!/usr/bin/env python3
"""
Cloud Shorts Factory — Audio, Word-Timestamp & Procedural SFX Engine.

Pipeline:
1. Synthesizes narration via Kokoro ONNX (if local model weights exist) or
   falls back cleanly to Edge-TTS neural voices (lively +10% rate, +3Hz pitch)
   with native word-level timestamps.
2. Trims dead air with ffmpeg `silenceremove` targeting ~3.7-4.0 words/sec.
3. Aligns word timestamps to the trimmed audio and extracts a 30 fps RMS
   mouth-sync envelope for Pip's talking rig.
4. Synthesizes royalty-free SFX cues (whoosh, pop, impact, riser) + a warm
   subtle background bed sidechain-ducked under active speech.
5. Normalizes final mix to -14 LUFS (48 kHz stereo WAV) and writes:
   - <episode_dir>/mix.wav
   - <episode_dir>/words.json
   - <episode_dir>/episode.json
   - public/episodes/<episode_id>/mix.wav (lightweight copy for Remotion)
"""

import argparse
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
FPS = 30
REPO_ROOT = Path(__file__).resolve().parent.parent


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}")
    return proc


def try_kokoro_tts(text: str, out_wav: Path) -> bool:
    """Attempts local Kokoro ONNX TTS if model weights are cached in .cache/kokoro/."""
    model_dir = REPO_ROOT / ".cache" / "kokoro"
    model_path = model_dir / "kokoro-v1.0.onnx"
    voices_path = model_dir / "voices-v1.0.bin"
    if not (model_path.exists() and voices_path.exists()):
        return False
    try:
        from kokoro_onnx import Kokoro

        kokoro = Kokoro(str(model_path), str(voices_path))
        samples, sample_rate = kokoro.create(text, voice="af_heart", speed=1.12, lang="en-us")
        sf.write(str(out_wav), samples, sample_rate)
        print("[TTS] Generated narration with Kokoro ONNX (af_heart)")
        return True
    except Exception as exc:
        print(f"[TTS] Kokoro unavailable ({exc}); falling back to Edge-TTS.", file=sys.stderr)
        return False


async def run_edge_tts(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> list[dict]:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    raw_words: list[dict] = []
    with open(out_mp3, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                raw_words.append({
                    "word": chunk["text"],
                    "start": round(start_s, 4),
                    "end": round(start_s + dur_s, 4),
                })
    return raw_words


def try_edge_tts(text: str, out_wav: Path, voice: str) -> tuple[bool, list[dict]]:
    tmp_mp3 = out_wav.with_suffix(".raw.mp3")
    try:
        words = asyncio.run(run_edge_tts(text, tmp_mp3, voice=voice, rate="+10%", pitch="+3Hz"))
        if not tmp_mp3.exists() or tmp_mp3.stat().st_size < 1000:
            return False, []
        run_cmd([
            "ffmpeg", "-y", "-i", str(tmp_mp3),
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
        ])
        tmp_mp3.unlink(missing_ok=True)
        print(f"[TTS] Generated narration with Edge-TTS neural voice ({voice}, rate=+10%, pitch=+3Hz)")
        return True, words
    except Exception as exc:
        tmp_mp3.unlink(missing_ok=True)
        print(f"[TTS] Edge-TTS failed ({exc}); trying espeak-ng emergency fallback.", file=sys.stderr)
        return False, []


def fallback_espeak_tts(text: str, out_wav: Path) -> None:
    tmp_raw = out_wav.with_suffix(".espeak.wav")
    run_cmd(["espeak-ng", "-v", "en-us+m3", "-s", "178", "-p", "54", "-w", str(tmp_raw), text])
    run_cmd([
        "ffmpeg", "-y", "-i", str(tmp_raw),
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
    ])
    tmp_raw.unlink(missing_ok=True)
    print("[TTS] Generated narration with espeak-ng emergency offline fallback")


def trim_silence_and_pace(raw_wav: Path, trimmed_wav: Path, target_min_wps: float = 3.5) -> float:
    """
    Uses ffmpeg silenceremove to eliminate dead air at start/end and tighten
    internal gaps so narration feels crisp (~3.7-4.0 words/sec) and starts on frame 2.
    """
    af = (
        "highpass=f=85,"
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-38dB:"
        "stop_periods=-1:stop_duration=0.14:stop_threshold=-38dB,"
        "adelay=65|65,"
        "apad=pad_dur=0.22"
    )
    run_cmd([
        "ffmpeg", "-y", "-i", str(raw_wav),
        "-af", af,
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
        str(trimmed_wav),
    ])
    data, sr = sf.read(str(trimmed_wav))
    return len(data) / float(sr)


def align_word_timings(text: str, raw_words: list[dict], voice_samples: np.ndarray, sr: int) -> list[dict]:
    """
    Maps word timings onto the trimmed speech region using speech energy bounds
    so captions and lip-sync lock tightly onto the trimmed waveform.
    """
    tokens = [w for w in re.findall(r"[^\s]+", text) if w]
    if not tokens:
        return []

    # Detect active speech start and end in trimmed waveform
    abs_sig = np.abs(voice_samples)
    win = max(1, int(sr * 0.015))
    env = np.convolve(abs_sig, np.ones(win) / win, mode="same")
    peak = float(np.max(env)) if len(env) else 1.0
    active_idx = np.where(env > peak * 0.06)[0]
    if len(active_idx) > 0:
        speech_start = active_idx[0] / float(sr)
        speech_end = active_idx[-1] / float(sr)
    else:
        speech_start = 0.06
        speech_end = max(0.5, len(voice_samples) / float(sr) - 0.15)

    speech_span = max(0.35, speech_end - speech_start)

    if raw_words and len(raw_words) == len(tokens):
        raw_start = raw_words[0]["start"]
        raw_end = max(raw_words[-1]["end"], raw_start + 0.25)
        raw_span = raw_end - raw_start
        aligned = []
        for tok, rw in zip(tokens, raw_words):
            s = speech_start + ((rw["start"] - raw_start) / raw_span) * speech_span
            e = speech_start + ((rw["end"] - raw_start) / raw_span) * speech_span
            aligned.append({
                "word": tok,
                "start": round(max(0.0, s), 3),
                "end": round(max(s + 0.08, e), 3),
            })
        return aligned

    # Syllable-weighted proportional alignment fallback (for Kokoro or offline fallback)
    weights = []
    for tok in tokens:
        clean = re.sub(r"[^A-Za-z0-9]", "", tok)
        syl = max(1, len(re.findall(r"[aeiouyAEIOUY]+", clean)))
        pause_bonus = 0.45 if re.search(r"[.,!?]$", tok) else 0.0
        weights.append(syl * 0.7 + max(1, len(clean)) * 0.14 + pause_bonus)

    total_w = sum(weights)
    cursor = speech_start
    aligned = []
    for tok, w in zip(tokens, weights):
        dur = (w / total_w) * speech_span
        aligned.append({
            "word": tok,
            "start": round(cursor, 3),
            "end": round(cursor + max(0.08, dur), 3),
        })
        cursor += dur
    return aligned


def compute_mouth_envelope(voice_samples: np.ndarray, sr: int, total_frames: int) -> list[float]:
    """Extracts smooth 30 fps mouth openness values (0..1) from voice RMS."""
    spf = sr / float(FPS)
    rms_vals = []
    for f in range(total_frames):
        i0 = int(f * spf)
        i1 = min(len(voice_samples), int((f + 1) * spf))
        if i0 >= len(voice_samples) or i1 <= i0:
            rms_vals.append(0.0)
        else:
            seg = voice_samples[i0:i1]
            rms_vals.append(float(np.sqrt(np.mean(seg * seg))))

    arr = np.array(rms_vals, dtype=np.float64)
    p95 = float(np.percentile(arr[arr > 1e-4], 95)) if np.any(arr > 1e-4) else 0.1
    norm = np.clip(arr / max(p95, 1e-4), 0.0, 1.0)
    # Light 3-frame smoothing for natural mouth movement without jitter
    smooth = np.convolve(norm, np.array([0.22, 0.56, 0.22]), mode="same")
    smooth[smooth < 0.09] = 0.0
    return [round(float(v), 3) for v in smooth]


def synth_sfx(kind: str, sr: int = SR) -> np.ndarray:
    """Procedural royalty-free stereo SFX synthesis."""
    rng = np.random.default_rng(42)

    if kind == "whoosh":
        dur = 0.42
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        # Split into 3 swept frequency bands for rich cinematic air whoosh
        env = np.sin(np.pi * (t / dur)) ** 1.6
        b_lo, a_lo = signal.butter(2, [220 / (sr / 2), 950 / (sr / 2)], btype="band")
        b_hi, a_hi = signal.butter(2, [900 / (sr / 2), 3400 / (sr / 2)], btype="band")
        lo = signal.lfilter(b_lo, a_lo, noise)
        hi = signal.lfilter(b_hi, a_hi, noise)
        sweep = np.sin(np.pi * np.clip((t - 0.05) / (dur * 0.75), 0, 1))
        tone = np.sin(2 * np.pi * (160 + 260 * sweep) * t) * 0.18
        mono = (lo * (1.0 - 0.5 * sweep) + hi * sweep * 0.85 + tone) * env
        mono /= max(np.max(np.abs(mono)), 1e-5)
        # Subtle stereo pan sweep left -> right
        pan = np.linspace(0.35, 0.65, n)
        return np.stack([mono * (1 - pan) * 1.4, mono * pan * 1.4], axis=1)

    if kind == "pop":
        dur = 0.12
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 560 * np.exp(-t * 28.0) + 150
        phase = 2 * np.pi * np.cumsum(freq) / sr
        env = np.exp(-t * 36.0) * (1 - np.exp(-t * 400.0))
        mono = np.sin(phase) * env
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind == "impact":
        dur = 0.32
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 150 * np.exp(-t * 16.0) + 44
        phase = 2 * np.pi * np.cumsum(freq) / sr
        sub = np.sin(phase) * np.exp(-t * 11.0)
        click = rng.standard_normal(n) * np.exp(-t * 55.0) * 0.45
        b, a = signal.butter(2, 1600 / (sr / 2), btype="low")
        mono = sub + signal.lfilter(b, a, click)
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    # riser
    dur = 0.85
    n = int(sr * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    prog = t / dur
    freq = 180 * (3.2 ** prog)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    noise = rng.standard_normal(n)
    b, a = signal.butter(2, [600 / (sr / 2), 4200 / (sr / 2)], btype="band")
    air = signal.lfilter(b, a, noise) * (prog ** 2.2) * 0.45
    mono = (np.sin(phase) * 0.55 + air) * (prog ** 1.5) * np.clip((dur - t) / 0.04, 0, 1)
    mono /= max(np.max(np.abs(mono)), 1e-5)
    return np.stack([mono, mono], axis=1)


def synth_background_bed(total_samples: int, sr: int = SR) -> np.ndarray:
    """
    Synthesizes a warm, upbeat, royalty-free marimba/pad background bed
    (subtle and clean so it sits smoothly underneath narration).
    """
    t = np.linspace(0, total_samples / float(sr), total_samples, endpoint=False)
    # Warm uplifting progression: Cmaj7 -> Am7 -> Fmaj7 -> G6 (1.25s per chord)
    chords = [
        [261.63, 329.63, 392.00, 493.88],
        [220.00, 261.63, 329.63, 392.00],
        [174.61, 220.00, 261.63, 329.63],
        [196.00, 246.94, 293.66, 329.63],
    ]
    bed_l = np.zeros(total_samples, dtype=np.float64)
    bed_r = np.zeros(total_samples, dtype=np.float64)

    chord_dur = 1.25
    beat_dur = 0.3125  # 96 BPM gentle pulse
    total_dur = total_samples / float(sr)

    # Soft warm pad layer
    idx = 0
    cur = 0.0
    while cur < total_dur:
        notes = chords[idx % len(chords)]
        i0 = int(cur * sr)
        i1 = min(total_samples, int((cur + chord_dur) * sr))
        seg_t = t[i0:i1] - cur
        env = np.minimum(seg_t / 0.08, 1.0) * np.minimum((chord_dur - seg_t) / 0.12, 1.0)
        env = np.clip(env, 0.0, 1.0)
        pad = sum(np.sin(2 * np.pi * f * 0.5 * seg_t) for f in notes) * 0.14 * env
        bed_l[i0:i1] += pad
        bed_r[i0:i1] += pad
        cur += chord_dur
        idx += 1

    # Gentle marimba plucks on 8th/quarter beats
    b_idx = 0
    cur = 0.0
    while cur < total_dur:
        notes = chords[int(cur / chord_dur) % len(chords)]
        note = notes[b_idx % len(notes)]
        i0 = int(cur * sr)
        i1 = min(total_samples, int((cur + 0.28) * sr))
        seg_t = t[i0:i1] - cur
        pluck = (np.sin(2 * np.pi * note * seg_t) + 0.25 * np.sin(2 * np.pi * note * 2 * seg_t))
        pluck *= np.exp(-seg_t * 14.0) * 0.18
        pan = 0.38 if (b_idx % 2 == 0) else 0.62
        bed_l[i0:i1] += pluck * (1 - pan) * 1.4
        bed_r[i0:i1] += pluck * pan * 1.4
        cur += beat_dur
        b_idx += 1

    # Gentle low-pass to keep vocal midrange crystal clear
    b, a = signal.butter(2, 2200 / (sr / 2), btype="low")
    bed_l = signal.lfilter(b, a, bed_l)
    bed_r = signal.lfilter(b, a, bed_r)

    # Fade in/out cleanly
    fade_in = min(int(0.08 * sr), total_samples)
    fade_out = min(int(0.25 * sr), total_samples)
    bed_l[:fade_in] *= np.linspace(0, 1, fade_in)
    bed_r[:fade_in] *= np.linspace(0, 1, fade_in)
    bed_l[-fade_out:] *= np.linspace(1, 0, fade_out)
    bed_r[-fade_out:] *= np.linspace(1, 0, fade_out)

    bed = np.stack([bed_l, bed_r], axis=1)
    peak = max(np.max(np.abs(bed)), 1e-5)
    return bed / peak


def normalize_lufs(in_wav: Path, out_wav: Path) -> None:
    """Two-pass ffmpeg loudnorm targeting exact -14.0 LUFS integrated loudness."""
    measure = subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(in_wav),
            "-af", "loudnorm=I=-14:TP=-1.0:LRA=4:print_format=json",
            "-f", "null", "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    m = re.search(r"\{[\s\S]*?\"input_i\"[\s\S]*?\}", measure.stderr)
    if m:
        stats = json.loads(m.group(0))
        af = (
            f"loudnorm=I=-14:TP=-1.0:LRA=4:linear=true:"
            f"measured_I={stats['input_i']}:"
            f"measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:"
            f"measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}"
        )
    else:
        af = "loudnorm=I=-14:TP=-1.0:LRA=4:linear=true"

    run_cmd([
        "ffmpeg", "-y", "-i", str(in_wav),
        "-af", af,
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Build TTS voice, word timestamps, SFX, and -14 LUFS mix.")
    parser.add_argument("--episode", required=True, help="Path to episode directory (e.g. episodes/EP000_TEST)")
    args = parser.parse_args()

    ep_dir = Path(args.episode).resolve()
    script_path = ep_dir / "script.json"
    if not script_path.exists():
        raise FileNotFoundError(f"Missing {script_path}")

    script = json.loads(script_path.read_text(encoding="utf-8"))
    ep_id = script["episodeId"]
    text = script["text"].strip()
    voice = script.get("voice", "en-US-AndrewMultilingualNeural")

    raw_wav = ep_dir / "voice_raw.wav"
    trimmed_wav = ep_dir / "voice_trimmed.wav"
    premix_wav = ep_dir / "premix.wav"
    mix_wav = ep_dir / "mix.wav"

    # 1. TTS synthesis (Kokoro first -> Edge-TTS neural -> espeak fallback)
    raw_words: list[dict] = []
    if not try_kokoro_tts(text, raw_wav):
        ok, raw_words = try_edge_tts(text, raw_wav, voice=voice)
        if not ok:
            fallback_espeak_tts(text, raw_wav)

    # 2. Trim dead air via ffmpeg
    trimmed_dur = trim_silence_and_pace(raw_wav, trimmed_wav)
    voice_mono, sr = sf.read(str(trimmed_wav))
    if voice_mono.ndim > 1:
        voice_mono = voice_mono.mean(axis=1)

    # Determine final episode duration
    requested_dur = float(script.get("durationSeconds", 0))
    final_dur = max(requested_dur, trimmed_dur + 0.15)
    total_frames = int(math.ceil(final_dur * FPS))
    total_samples = int(math.ceil((total_frames / float(FPS)) * SR))

    # Pad voice to full episode length
    voice_padded = np.zeros(total_samples, dtype=np.float64)
    n_copy = min(len(voice_mono), total_samples)
    voice_padded[:n_copy] = voice_mono[:n_copy]
    voice_peak = max(float(np.max(np.abs(voice_padded))), 1e-5)
    voice_norm = (voice_padded / voice_peak) * 0.85

    # 3. Align word timestamps & extract 30fps lip-sync envelope
    words = align_word_timings(text, raw_words, voice_mono, sr)
    mouth_env = compute_mouth_envelope(voice_padded, SR, total_frames)

    # Compute measured words/sec over active speech span
    speech_span = max(0.2, (words[-1]["end"] - words[0]["start"]) if words else trimmed_dur)
    wps = len(words) / speech_span
    print(f"[AUDIO] Trimmed voice: {trimmed_dur:.2f}s | Words: {len(words)} | Pacing: {wps:.2f} words/sec")

    # 4. Synthesize background bed & sidechain-duck underneath active voice
    bed = synth_background_bed(total_samples, SR)
    abs_v = np.abs(voice_norm)
    duck_win = int(SR * 0.12)
    voice_activity = np.convolve(abs_v, np.ones(duck_win) / duck_win, mode="same")
    duck_mask = np.clip(voice_activity * 10.0, 0.0, 1.0)
    # Bed sits gently at -17 dB in gaps and ducks down to -23 dB during speech
    bed_gain = (0.14 * (1.0 - duck_mask) + 0.068 * duck_mask)[:, None]
    mix = np.stack([voice_norm, voice_norm], axis=1) + bed * bed_gain

    # 5. Layer procedural SFX cues
    for cue in script.get("sfxCues", []):
        sfx = synth_sfx(cue["type"], SR)
        gain_db = float(cue.get("gainDb", -7.5))
        gain = 10.0 ** (gain_db / 20.0)
        start_idx = int(max(0.0, float(cue["time"])) * SR)
        end_idx = min(total_samples, start_idx + len(sfx))
        if end_idx > start_idx:
            mix[start_idx:end_idx] += sfx[: end_idx - start_idx] * gain

    # Prevent hard digital clipping prior to loudnorm
    peak = max(float(np.max(np.abs(mix))), 1.0)
    mix = (mix / peak) * 0.92
    sf.write(str(premix_wav), mix, SR, subtype="PCM_16")

    # 6. Normalize final mix to -14 LUFS
    normalize_lufs(premix_wav, mix_wav)

    # Clean intermediate raw files
    raw_wav.unlink(missing_ok=True)
    premix_wav.unlink(missing_ok=True)

    # Copy lightweight mix.wav into public/episodes/<EP>/ so Remotion can play it
    pub_ep_dir = REPO_ROOT / "public" / "episodes" / ep_id
    pub_ep_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mix_wav, pub_ep_dir / "mix.wav")

    # Save words.json & complete episode.json for Remotion
    (ep_dir / "words.json").write_text(json.dumps(words, indent=2), encoding="utf-8")

    episode_config = {
        "episodeId": ep_id,
        "title": script.get("title", ep_id),
        "fps": FPS,
        "durationInFrames": total_frames,
        "world": script.get("world", "street"),
        "mood": script.get("mood", "day"),
        "dofStrength": script.get("dofStrength", 1.0),
        "audioSrc": f"episodes/{ep_id}/mix.wav",
        "words": words,
        "mouthEnvelope": mouth_env,
        "cameraKeys": script.get("cameraKeys", []),
        "expressionBeats": script.get("expressionBeats", []),
        "impactKicks": script.get("impactKicks", []),
    }
    (ep_dir / "episode.json").write_text(json.dumps(episode_config, indent=2), encoding="utf-8")

    print(f"[AUDIO] Wrote {mix_wav} ({final_dur:.2f}s, {total_frames} frames @ {FPS}fps)")
    print(f"[AUDIO] Wrote {ep_dir / 'words.json'} and {ep_dir / 'episode.json'}")


if __name__ == "__main__":
    main()
