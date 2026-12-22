#!/usr/bin/env python3
"""
Cloud Shorts Factory — Pro Audio, Word-Timestamp & Procedural SFX Engine.

Pipeline:
1. Synthesizes narration via Kokoro ONNX (if local weights exist in .cache/kokoro/)
   or falls back cleanly to lively Edge-TTS neural voices (+12% rate, +3Hz pitch)
   with native WordBoundary timings.
2. Aggressively trims dead air (pauses > 0.12s) via ffmpeg `silenceremove` targeting
   ~3.8 words/sec with ZERO trailing silence (exact trimmed voice + 0.25s tail).
3. Aligns word timestamps tightly to the trimmed speech waveform using energy-based
   pause mapping and extracts a 30 fps normalized mouth-sync envelope for Pip.
4. Synthesizes a warm, sneaky storytelling pluck/marimba background rhythm ducked
   strictly to -20 dB underneath active speech (with optional mood shift at pivotTime).
5. Layers procedural royalty-free SFX:
   - whoosh  : fast whip-pan / scene transition air sweep
   - pop     : crisp expression / badge pop
   - cash    : bright cash-register / coin chime for dollar figures
   - paper   : crisp paper rustle / ticket flick
   - stamp   : heavy rubber stamp thud + sub impact ("REVOKED")
   - impact  : punchy low hit
   - riser   : subtle tension build
6. Two-pass ffmpeg `loudnorm` to -14.0 LUFS (48 kHz stereo WAV).
"""

import argparse
import asyncio
import json
import math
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
        samples, sample_rate = kokoro.create(text, voice="af_heart", speed=1.15, lang="en-us")
        sf.write(str(out_wav), samples, sample_rate)
        print("[TTS] Generated narration with Kokoro ONNX (af_heart)")
        return True
    except Exception as exc:
        print(f"[TTS] Kokoro unavailable ({exc}); falling back to Edge-TTS.", file=sys.stderr)
        return False


async def run_edge_tts(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> list[dict]:
    import edge_tts

    communicate = edge_tts.Communicate(
        text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary"
    )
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


def try_edge_tts(text: str, out_wav: Path, voice: str, rate: str = "+18%", pitch: str = "+3Hz") -> tuple[bool, list[dict]]:
    tmp_mp3 = out_wav.with_suffix(".raw.mp3")
    candidates = [voice, "en-US-BrianNeural", "en-US-GuyNeural", "en-US-ChristopherNeural"]
    seen = set()
    voice_list = [v for v in candidates if not (v in seen or seen.add(v))]

    for v in voice_list:
        for attempt in range(2):
            try:
                words = asyncio.run(run_edge_tts(text, tmp_mp3, voice=v, rate=rate, pitch=pitch))
                if tmp_mp3.exists() and tmp_mp3.stat().st_size > 2000:
                    run_cmd([
                        "ffmpeg", "-y", "-i", str(tmp_mp3),
                        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
                    ])
                    tmp_mp3.unlink(missing_ok=True)
                    print(f"[TTS] Generated narration with Edge-TTS ({v}, rate={rate}, pitch={pitch}, words={len(words)})")
                    return True, words
            except Exception as exc:
                tmp_mp3.unlink(missing_ok=True)
                print(f"[TTS] Edge-TTS ({v}, try {attempt + 1}) error: {exc}", file=sys.stderr)
    return False, []


def fallback_espeak_tts(text: str, out_wav: Path) -> None:
    tmp_raw = out_wav.with_suffix(".espeak.wav")
    run_cmd(["espeak-ng", "-v", "en-us+m3", "-s", "185", "-p", "54", "-w", str(tmp_raw), text])
    run_cmd([
        "ffmpeg", "-y", "-i", str(tmp_raw),
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
    ])
    tmp_raw.unlink(missing_ok=True)
    print("[TTS] Generated narration with espeak-ng emergency offline fallback")


def trim_pauses_with_mapping(
    raw_wav: Path,
    trimmed_wav: Path,
    raw_words: list[dict],
    max_pause_s: float = 0.12,
    lead_in_s: float = 0.04,
    voice_tempo: float = 1.0,
) -> tuple[np.ndarray, float, list[dict]]:
    """
    Aggressively removes leading/trailing silence and clamps any internal pause
    longer than `max_pause_s` (0.12s) directly in sample space while applying the
    EXACT same time mapping to `raw_words` so captions stay 100% locked to every
    word across a 50-second narration with ZERO drift!
    """
    # Light vocal clarity EQ + gentle compression + optional pitch-preserving atempo
    clean_wav = raw_wav.with_suffix(".clean.wav")
    tempo_filter = f",atempo={voice_tempo:.4f}" if abs(voice_tempo - 1.0) > 0.005 else ""
    run_cmd([
        "ffmpeg", "-y", "-i", str(raw_wav),
        "-af", f"highpass=f=85,equalizer=f=3200:t=q:w=1.2:g=2.0,acompressor=threshold=-18dB:ratio=2.8:attack=5:release=60{tempo_filter}",
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(clean_wav),
    ])
    if abs(voice_tempo - 1.0) > 0.005 and raw_words:
        raw_words = [
            {
                "word": w["word"],
                "start": float(w["start"]) / voice_tempo,
                "end": float(w["end"]) / voice_tempo,
            }
            for w in raw_words
        ]
    samples, sr = sf.read(str(clean_wav))
    clean_wav.unlink(missing_ok=True)
    if samples.ndim > 1:
        samples = samples.mean(axis=1)

    # Compute 10ms RMS energy envelope to detect true pauses
    frame_len = int(sr * 0.01)
    n_blocks = len(samples) // frame_len
    blocks = samples[: n_blocks * frame_len].reshape(n_blocks, frame_len)
    rms = np.sqrt(np.mean(blocks * blocks, axis=1))
    peak_rms = float(np.percentile(rms, 98)) if len(rms) else 1.0
    thresh = max(1e-4, peak_rms * 0.045)
    is_speech = rms > thresh

    # Dilate speech mask by 20ms (2 blocks) to preserve soft consonants/tails
    dilated = is_speech.copy()
    for offset in (-2, -1, 1, 2):
        shifted = np.roll(is_speech, offset)
        if offset < 0:
            shifted[offset:] = False
        else:
            shifted[:offset] = False
        dilated |= shifted

    active = np.where(dilated)[0]
    if len(active) == 0:
        sf.write(str(trimmed_wav), samples, sr, subtype="PCM_16")
        return samples, len(samples) / float(sr), raw_words

    first_blk = int(active[0])
    last_blk = int(active[-1]) + 1

    # Build kept sample spans (clamping internal silent runs to <= max_pause_s)
    max_pause_blks = max(1, int(round(max_pause_s / 0.01)))
    keep_spans: list[tuple[int, int]] = []  # (start_sample, end_sample) in original audio
    i = first_blk
    while i < last_blk:
        if dilated[i]:
            j = i
            while j < last_blk and dilated[j]:
                j += 1
            keep_spans.append((i * frame_len, min(len(samples), j * frame_len)))
            i = j
        else:
            j = i
            while j < last_blk and not dilated[j]:
                j += 1
            pause_len = j - i
            keep_blks = min(pause_len, max_pause_blks)
            if keep_blks > 0:
                keep_spans.append((i * frame_len, min(len(samples), (i + keep_blks) * frame_len)))
            i = j

    # Merge contiguous spans & assemble trimmed waveform with 4ms crossfade at cuts
    merged: list[tuple[int, int]] = []
    for s0, s1 in keep_spans:
        if merged and s0 <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], s1))
        else:
            merged.append((s0, s1))

    lead_samples = int(lead_in_s * sr)
    fade_n = int(0.004 * sr)
    out_chunks = [np.zeros(lead_samples, dtype=np.float64)]
    span_map: list[tuple[float, float, float]] = []  # (orig_start_s, orig_end_s, new_start_s)
    cursor_samples = lead_samples

    for idx_sp, (s0, s1) in enumerate(merged):
        seg = samples[s0:s1].astype(np.float64).copy()
        if len(seg) > fade_n * 2:
            if idx_sp > 0:
                seg[:fade_n] *= np.linspace(0, 1, fade_n)
            if idx_sp < len(merged) - 1:
                seg[-fade_n:] *= np.linspace(1, 0, fade_n)
        span_map.append((s0 / float(sr), s1 / float(sr), cursor_samples / float(sr)))
        out_chunks.append(seg)
        cursor_samples += len(seg)

    trimmed = np.concatenate(out_chunks)
    sf.write(str(trimmed_wav), trimmed, sr, subtype="PCM_16")

    def map_time(orig_t: float) -> float:
        for os0, os1, ns0 in span_map:
            if orig_t <= os0:
                return ns0
            if os0 <= orig_t <= os1:
                return ns0 + (orig_t - os0)
        if span_map:
            os0, os1, ns0 = span_map[-1]
            return ns0 + (os1 - os0)
        return orig_t

    mapped_words = []
    for w in raw_words:
        ms = map_time(float(w["start"]))
        me = map_time(float(w["end"]))
        mapped_words.append({
            "word": w["word"],
            "start": round(max(0.0, ms), 3),
            "end": round(max(ms + 0.06, me), 3),
        })

    return trimmed, len(trimmed) / float(sr), mapped_words


def finalize_word_timings(text: str, mapped_words: list[dict], voice_samples: np.ndarray, sr: int) -> list[dict]:
    """
    Preserves punctuation from the canonical script text while locking onto
    exact mapped Edge-TTS timestamps (or syllable-weighted fallback).
    """
    tokens = [w for w in re.findall(r"[^\s]+", text) if w]
    if not tokens:
        return []

    if mapped_words:
        # Match tokens greedily (Edge-TTS sometimes splits hyphenated words like "first-class" or "$21")
        def norm_tok(s: str) -> str:
            return re.sub(r"[^a-z0-9]", "", s.lower())

        aligned: list[dict] = []
        mw_idx = 0
        for tok in tokens:
            if mw_idx >= len(mapped_words):
                prev_e = aligned[-1]["end"] if aligned else 0.05
                aligned.append({"word": tok, "start": round(prev_e, 3), "end": round(prev_e + 0.14, 3)})
                continue
            target_n = norm_tok(tok)
            w_start = mapped_words[mw_idx]["start"]
            w_end = mapped_words[mw_idx]["end"]
            acc = norm_tok(mapped_words[mw_idx]["word"])
            mw_idx += 1
            # Consume split sub-tokens (e.g., "twenty" + "one" for "twenty-one")
            while mw_idx < len(mapped_words) and len(acc) < len(target_n) and target_n.startswith(acc + norm_tok(mapped_words[mw_idx]["word"])):
                acc += norm_tok(mapped_words[mw_idx]["word"])
                w_end = mapped_words[mw_idx]["end"]
                mw_idx += 1
            aligned.append({
                "word": tok,
                "start": round(w_start, 3),
                "end": round(max(w_start + 0.07, w_end), 3),
            })
        return aligned

    # Fallback syllable-weighted alignment
    dur_total = len(voice_samples) / float(sr)
    speech_start = 0.04
    speech_span = max(0.35, dur_total - 0.06)
    weights = []
    for tok in tokens:
        clean = re.sub(r"[^A-Za-z0-9]", "", tok)
        syl = max(1, len(re.findall(r"[aeiouyAEIOUY]+", clean)))
        pause_bonus = 0.35 if re.search(r"[.,!?]$", tok) else 0.0
        weights.append(syl * 0.72 + max(1, len(clean)) * 0.12 + pause_bonus)
    total_w = sum(weights)
    cursor = speech_start
    aligned = []
    for tok, w in zip(tokens, weights):
        dur = (w / total_w) * speech_span
        aligned.append({
            "word": tok,
            "start": round(cursor, 3),
            "end": round(cursor + max(0.07, dur), 3),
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
    smooth = np.convolve(norm, np.array([0.2, 0.6, 0.2]), mode="same")
    smooth[smooth < 0.08] = 0.0
    return [round(float(v), 3) for v in smooth]


def synth_sfx(kind: str, sr: int = SR) -> np.ndarray:
    """Procedural royalty-free stereo SFX suite."""
    rng = np.random.default_rng(101)

    if kind == "whoosh":
        dur = 0.34
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        env = np.sin(np.pi * (t / dur)) ** 1.4
        b_lo, a_lo = signal.butter(2, [240 / (sr / 2), 1100 / (sr / 2)], btype="band")
        b_hi, a_hi = signal.butter(2, [1000 / (sr / 2), 3800 / (sr / 2)], btype="band")
        lo = signal.lfilter(b_lo, a_lo, noise)
        hi = signal.lfilter(b_hi, a_hi, noise)
        sweep = np.sin(np.pi * np.clip((t - 0.03) / (dur * 0.78), 0, 1))
        tone = np.sin(2 * np.pi * (180 + 300 * sweep) * t) * 0.14
        mono = (lo * (1.0 - 0.45 * sweep) + hi * sweep * 0.85 + tone) * env
        mono /= max(np.max(np.abs(mono)), 1e-5)
        pan = np.linspace(0.32, 0.68, n)
        return np.stack([mono * (1 - pan) * 1.35, mono * pan * 1.35], axis=1)

    if kind == "pop":
        dur = 0.11
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 590 * np.exp(-t * 30.0) + 160
        phase = 2 * np.pi * np.cumsum(freq) / sr
        env = np.exp(-t * 38.0) * (1 - np.exp(-t * 450.0))
        mono = np.sin(phase) * env
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind in ("cash", "chime"):
        # Bright metallic cash-register / double coin chime
        dur = 0.48
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        # Mechanical latch click + two crisp bell chimes (E6 -> B6)
        click = rng.standard_normal(n) * np.exp(-t * 95.0) * 0.35
        b_c, a_c = signal.butter(2, [1400 / (sr / 2), 6000 / (sr / 2)], btype="band")
        click = signal.lfilter(b_c, a_c, click)
        bell1 = (np.sin(2 * np.pi * 1318.5 * t) + 0.45 * np.sin(2 * np.pi * 2637.0 * t)) * np.exp(-t * 11.0)
        t2 = np.maximum(0.0, t - 0.065)
        mask2 = (t >= 0.065).astype(np.float64)
        bell2 = mask2 * (np.sin(2 * np.pi * 1975.5 * t2) + 0.35 * np.sin(2 * np.pi * 3951.0 * t2)) * np.exp(-t2 * 9.5)
        mono = click + 0.65 * bell1 + 0.85 * bell2
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono * 0.95, mono * 1.05], axis=1)

    if kind == "paper":
        # Crisp paper flick / ticket rustle
        dur = 0.24
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        b, a = signal.butter(2, [1800 / (sr / 2), 6800 / (sr / 2)], btype="band")
        crisp = signal.lfilter(b, a, noise)
        env = (
            np.exp(-((t - 0.045) / 0.022) ** 2)
            + 0.72 * np.exp(-((t - 0.115) / 0.032) ** 2)
            + 0.35 * np.exp(-((t - 0.18) / 0.026) ** 2)
        )
        mono = crisp * env
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono * 1.05, mono * 0.92], axis=1)

    if kind == "stamp":
        # Heavy rubber stamp thud + desk slam + brief rattle
        dur = 0.38
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 165 * np.exp(-t * 22.0) + 46
        phase = 2 * np.pi * np.cumsum(freq) / sr
        thud = np.sin(phase) * np.exp(-t * 10.5)
        slap_noise = rng.standard_normal(n) * np.exp(-t * 65.0)
        b_s, a_s = signal.butter(2, [350 / (sr / 2), 2600 / (sr / 2)], btype="band")
        slap = signal.lfilter(b_s, a_s, slap_noise) * 0.85
        # Tiny secondary settle bounce at 65ms
        t_b = np.maximum(0.0, t - 0.065)
        bounce = (t >= 0.065) * np.sin(2 * np.pi * 88 * t_b) * np.exp(-t_b * 32.0) * 0.25
        mono = thud + slap + bounce
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    if kind == "impact":
        dur = 0.28
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 145 * np.exp(-t * 18.0) + 42
        phase = 2 * np.pi * np.cumsum(freq) / sr
        sub = np.sin(phase) * np.exp(-t * 12.0)
        click = rng.standard_normal(n) * np.exp(-t * 58.0) * 0.42
        b, a = signal.butter(2, 1600 / (sr / 2), btype="low")
        mono = sub + signal.lfilter(b, a, click)
        mono /= max(np.max(np.abs(mono)), 1e-5)
        return np.stack([mono, mono], axis=1)

    # riser
    dur = 0.75
    n = int(sr * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    prog = t / dur
    freq = 190 * (3.0 ** prog)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    noise = rng.standard_normal(n)
    b, a = signal.butter(2, [650 / (sr / 2), 4200 / (sr / 2)], btype="band")
    air = signal.lfilter(b, a, noise) * (prog ** 2.2) * 0.42
    mono = (np.sin(phase) * 0.5 + air) * (prog ** 1.5) * np.clip((dur - t) / 0.04, 0, 1)
    mono /= max(np.max(np.abs(mono)), 1e-5)
    return np.stack([mono, mono], axis=1)


def synth_storytelling_bed(total_samples: int, pivot_time: float = -1.0, sr: int = SR, fade_out_s: float = 0.22) -> np.ndarray:
    """
    Synthesizes a warm, sneaky storytelling pizzicato/marimba rhythm bed
    (subtle rhythmic wooden plucks + warm upright bass pulse).
    Optionally shifts into a deeper detective minor groove past `pivot_time`.
    """
    t = np.linspace(0, total_samples / float(sr), total_samples, endpoint=False)
    total_dur = total_samples / float(sr)

    # 108 BPM sneaky storytelling eighth-note groove (~0.2778s per eighth)
    step_dur = 0.2778
    # Playful storytelling riff (D minor / F major sneaky walk)
    setup_bass = [146.83, 0, 164.81, 0, 174.61, 0, 164.81, 130.81]  # D3, E3, F3, E3, C3
    setup_pluck = [293.66, 349.23, 440.00, 349.23, 329.63, 392.00, 440.00, 392.00]
    # Deeper sneaky detective riff for the Beat 7-8 reveal
    reveal_bass = [110.00, 0, 116.54, 0, 130.81, 0, 116.54, 98.00]  # A2, Bb2, C3, Bb2, G2
    reveal_pluck = [220.00, 261.63, 329.63, 311.13, 293.66, 261.63, 246.94, 220.00]

    bed_l = np.zeros(total_samples, dtype=np.float64)
    bed_r = np.zeros(total_samples, dtype=np.float64)

    step = 0
    cur = 0.0
    while cur < total_dur:
        in_reveal = pivot_time > 0 and cur >= pivot_time
        bass_pat = reveal_bass if in_reveal else setup_bass
        pluck_pat = reveal_pluck if in_reveal else setup_pluck

        # Warm muted upright pizzicato bass on alternating pulses
        bf = bass_pat[step % len(bass_pat)]
        if bf > 0:
            i0 = int(cur * sr)
            i1 = min(total_samples, int((cur + 0.32) * sr))
            st = t[i0:i1] - cur
            bass = (np.sin(2 * np.pi * bf * st) + 0.35 * np.sin(2 * np.pi * bf * 2 * st)) * np.exp(-st * 9.5) * 0.55
            bed_l[i0:i1] += bass
            bed_r[i0:i1] += bass

        # Warm wooden marimba / pizzicato storytelling pluck (skip beat 3 occasionally for groove)
        if step % 4 != 3 or (step % 8 == 7):
            pf = pluck_pat[step % len(pluck_pat)]
            i0 = int(cur * sr)
            i1 = min(total_samples, int((cur + 0.22) * sr))
            st = t[i0:i1] - cur
            # Wooden marimba overtone (fundamental + 4th partial decay fast)
            pluck = (
                np.sin(2 * np.pi * pf * st) * np.exp(-st * 16.0)
                + 0.22 * np.sin(2 * np.pi * pf * 3.98 * st) * np.exp(-st * 42.0)
            ) * 0.42
            pan = 0.42 if (step % 2 == 0) else 0.58
            bed_l[i0:i1] += pluck * (1 - pan) * 1.4
            bed_r[i0:i1] += pluck * pan * 1.4

        # Subtle soft brushed-shaker tick on off-beats
        if step % 2 == 1:
            i0 = int(cur * sr)
            i1 = min(total_samples, int((cur + 0.045) * sr))
            st = t[i0:i1] - cur
            rng_s = np.random.default_rng(step + 7)
            tick = rng_s.standard_normal(i1 - i0) * np.exp(-st * 75.0) * 0.045
            bed_l[i0:i1] += tick
            bed_r[i0:i1] += tick

        cur += step_dur
        step += 1

    # Warm gentle low-pass so narration midrange stays 100% crisp and uncluttered
    b, a = signal.butter(2, 1850 / (sr / 2), btype="low")
    bed_l = signal.lfilter(b, a, bed_l)
    bed_r = signal.lfilter(b, a, bed_r)

    fade_in = min(int(0.06 * sr), total_samples)
    fade_out = min(int(fade_out_s * sr), total_samples)
    bed_l[:fade_in] *= np.linspace(0, 1, fade_in)
    bed_r[:fade_in] *= np.linspace(0, 1, fade_in)
    bed_l[-fade_out:] *= np.linspace(1, 0, fade_out)
    bed_r[-fade_out:] *= np.linspace(1, 0, fade_out)

    bed = np.stack([bed_l, bed_r], axis=1)
    # Normalize bed RMS so ducking gain in dB is exact
    rms_bed = max(float(np.sqrt(np.mean(bed * bed))), 1e-5)
    return bed / rms_bed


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
    parser.add_argument("--episode", required=True, help="Path to episode directory (e.g. episodes/EP001)")
    parser.add_argument("--reuse-voice", action="store_true", help="Reuse cached raw neural voice if present")
    args = parser.parse_args()

    ep_dir = Path(args.episode).resolve()
    script_path = ep_dir / "script.json"
    if not script_path.exists():
        raise FileNotFoundError(f"Missing {script_path}")

    # Load locked channel voice standard (config/channel_voice.json) as default
    channel_voice_cfg = {}
    cv_path = REPO_ROOT / "config" / "channel_voice.json"
    if cv_path.exists():
        channel_voice_cfg = json.loads(cv_path.read_text(encoding="utf-8"))

    script = json.loads(script_path.read_text(encoding="utf-8"))
    ep_id = script["episodeId"]
    text = script["text"].strip()
    voice = script.get("voice", channel_voice_cfg.get("voice", "en-US-AndrewMultilingualNeural"))
    rate = script.get("ttsRate", channel_voice_cfg.get("ttsRate", "+18%"))
    pitch = script.get("ttsPitch", channel_voice_cfg.get("ttsPitch", "+3Hz"))
    max_pause_s = float(script.get("maxPauseSeconds", channel_voice_cfg.get("maxPauseSeconds", 0.10)))

    raw_wav = ep_dir / "voice_cached.wav"
    raw_words_path = ep_dir / "raw_words_cached.json"
    trimmed_wav = ep_dir / "voice_trimmed.wav"
    premix_wav = ep_dir / "premix.wav"
    mix_wav = ep_dir / "mix.wav"

    # 1. TTS synthesis (or reuse cached neural voice)
    raw_words: list[dict] = []
    if args.reuse_voice and raw_wav.exists() and raw_words_path.exists():
        raw_words = json.loads(raw_words_path.read_text(encoding="utf-8"))
        print(f"[TTS] Reusing cached neural voice ({raw_wav.name}, {len(raw_words)} word boundaries)")
    else:
        if not try_kokoro_tts(text, raw_wav):
            ok, raw_words = try_edge_tts(text, raw_wav, voice=voice, rate=rate, pitch=pitch)
            if not ok:
                fallback_espeak_tts(text, raw_wav)
        raw_words_path.write_text(json.dumps(raw_words), encoding="utf-8")

    # 2. Aggressively trim dead air (>max_pause_s pauses) while preserving exact word mapping
    voice_tempo = float(script.get("voiceTempo", channel_voice_cfg.get("voiceTempo", 1.05)))
    voice_mono, trimmed_dur, mapped_words = trim_pauses_with_mapping(
        raw_wav, trimmed_wav, raw_words, max_pause_s=max_pause_s, voice_tempo=voice_tempo
    )

    # 3. ZERO DEAD AIR RULE: exact trimmed voiceover duration + tight tail (0.05s default for seamless loop)
    tail_s = float(script.get("tailSeconds", channel_voice_cfg.get("tailSeconds", 0.05)))
    final_dur = trimmed_dur + tail_s
    total_frames = int(math.ceil(final_dur * FPS))
    total_samples = int(math.ceil((total_frames / float(FPS)) * SR))

    voice_padded = np.zeros(total_samples, dtype=np.float64)
    n_copy = min(len(voice_mono), total_samples)
    voice_padded[:n_copy] = voice_mono[:n_copy]

    # RMS-normalize voice to consistent reference level (0.22 RMS) so -20 dB ducking is exact
    active_v = voice_padded[np.abs(voice_padded) > 0.005]
    voice_rms = max(float(np.sqrt(np.mean(active_v * active_v))) if len(active_v) else 0.1, 1e-4)
    voice_norm = voice_padded * (0.22 / voice_rms)
    # Soft limit peaks cleanly
    voice_norm = np.tanh(voice_norm * 1.15) / 1.15

    # 4. Finalize word timings & 30fps lip-sync envelope
    words = finalize_word_timings(text, mapped_words, voice_mono, SR)
    mouth_env = compute_mouth_envelope(voice_padded, SR, total_frames)

    speech_span = max(0.2, (words[-1]["end"] - words[0]["start"]) if words else trimmed_dur)
    wps = len(words) / speech_span
    print(f"[AUDIO] Trimmed voice: {trimmed_dur:.2f}s (+{tail_s:.2f}s tail = {final_dur:.2f}s, {total_frames} frames) | Words: {len(words)} | Pacing: {wps:.2f} words/sec")

    # 5. Synthesize sneaky storytelling pluck/marimba bed strictly ducked to -20 dB under voice
    pivot_time = float(script.get("musicPivotTime", -1.0))
    bed = synth_storytelling_bed(total_samples, pivot_time=pivot_time, sr=SR)
    abs_v = np.abs(voice_norm)
    duck_win = int(SR * 0.10)
    voice_activity = np.convolve(abs_v, np.ones(duck_win) / duck_win, mode="same")
    duck_mask = np.clip(voice_activity / 0.04, 0.0, 1.0)
    # Strictly -20 dB below voice RMS (0.22 * 0.10 = 0.022) under speech, -16 dB (0.035) in tiny pauses
    bed_gain = 0.035 * (1.0 - duck_mask) + 0.022 * duck_mask

    # 0.35s dramatic background-music duck right before the "You see" pivot beat
    if pivot_time > 0.35:
        dip_start = max(0, int((pivot_time - 0.35) * SR))
        dip_end = min(total_samples, int(pivot_time * SR))
        fade_len = min(int(0.06 * SR), max(1, (dip_end - dip_start) // 2))
        if dip_end > dip_start:
            dip_env = np.full(dip_end - dip_start, 0.08, dtype=np.float64)
            dip_env[:fade_len] = np.linspace(1.0, 0.08, fade_len)
            dip_env[-fade_len:] = np.linspace(0.08, 1.0, fade_len)
            bed_gain[dip_start:dip_end] *= dip_env

    mix = np.stack([voice_norm, voice_norm], axis=1) + bed * bed_gain[:, None]

    # 6. Layer procedural SFX cues (relative to voice RMS)
    for cue in script.get("sfxCues", []):
        sfx = synth_sfx(cue["type"], SR)
        gain_db = float(cue.get("gainDb", -9.0))
        gain = 0.36 * (10.0 ** (gain_db / 20.0))
        start_idx = int(max(0.0, float(cue["time"])) * SR)
        end_idx = min(total_samples, start_idx + len(sfx))
        if end_idx > start_idx:
            mix[start_idx:end_idx] += sfx[: end_idx - start_idx] * gain

    peak = max(float(np.max(np.abs(mix))), 1.0)
    mix = (mix / peak) * 0.92
    sf.write(str(premix_wav), mix, SR, subtype="PCM_16")

    # 7. Two-pass loudnorm to -14.0 LUFS
    normalize_lufs(premix_wav, mix_wav)

    premix_wav.unlink(missing_ok=True)

    # Copy lightweight mix.wav into public/episodes/<EP>/
    pub_ep_dir = REPO_ROOT / "public" / "episodes" / ep_id
    pub_ep_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mix_wav, pub_ep_dir / "mix.wav")

    (ep_dir / "words.json").write_text(json.dumps(words, indent=2), encoding="utf-8")

    episode_config = {
        "episodeId": ep_id,
        "title": script.get("title", ep_id),
        "fps": FPS,
        "durationInFrames": total_frames,
        "world": script.get("world", "street"),
        "mood": script.get("mood", "day"),
        "audioSrc": f"episodes/{ep_id}/mix.wav",
        "words": words,
        "mouthEnvelope": mouth_env,
        "cameraKeys": script.get("cameraKeys", []),
        "expressionBeats": script.get("expressionBeats", []),
        "moodBeats": script.get("moodBeats", []),
        "sceneBeats": script.get("sceneBeats", []),
        "impactKicks": script.get("impactKicks", []),
        "qaFrames": script.get("qaFrames", []),
    }
    (ep_dir / "episode.json").write_text(json.dumps(episode_config, indent=2), encoding="utf-8")
    print(f"[AUDIO] Wrote {mix_wav} and {ep_dir / 'episode.json'}")


if __name__ == "__main__":
    main()
