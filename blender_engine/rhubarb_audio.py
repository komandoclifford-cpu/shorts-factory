import json, subprocess
from pathlib import Path

RHUBARB_BIN = Path("tools_bin/rhubarb/rhubarb")
VOICE_CFG_PATH = Path("config/channel_voice.json")

# Side-character voices for dramatic shout/dialogue moments (like @Celyxi)
SIDE_VOICES = {
    "narrator": None,  # Loaded from config/channel_voice.json (locked EP002 v1 voice!)
    "shout_male": {"voice": "en-US-GuyNeural", "rate": "+12%", "pitch": "+4Hz"},
    "warm_female": {"voice": "en-US-AriaNeural", "rate": "+8%", "pitch": "+2Hz"},
    "stern_official": {"voice": "en-GB-RyanNeural", "rate": "+6%", "pitch": "-4Hz"},
}

def load_locked_voice() -> dict:
    if VOICE_CFG_PATH.exists():
        return json.loads(VOICE_CFG_PATH.read_text())
    return {"voice": "en-US-AndrewMultilingualNeural", "rate": "+10%", "pitch": "+0Hz"}

def run_rhubarb_lipsync(wav_path: str, dialog_txt_path: str, out_json_path: str) -> list:
    """Generate frame-accurate mouth shapes (A,B,C,D,E,F,G,H,X) from speech WAV."""
    if not RHUBARB_BIN.exists():
        raise FileNotFoundError(f"Missing Rhubarb binary at {RHUBARB_BIN}")
    cmd = [
        str(RHUBARB_BIN), "-f", "json",
        "-d", str(dialog_txt_path),
        "-o", str(out_json_path),
        str(wav_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    data = json.loads(Path(out_json_path).read_text())
    return data.get("mouthCues", [])

def sanitize_caption_segments(word_timings: list, max_words: int = 2) -> list:
    """Fix overlapping/double-stacked captions by enforcing strictly non-overlapping timestamps."""
    segs = []
    for i in range(0, len(word_timings), max_words):
        chunk = word_timings[i:i + max_words]
        start = float(chunk[0]["start"])
        end = float(chunk[-1]["end"])
        if segs and start < segs[-1]["end"]:
            segs[-1]["end"] = max(segs[-1]["start"] + 0.05, start - 0.01)
        segs.append({"start": start, "end": max(end, start + 0.08), "words": chunk})
    return segs

def pad_audio_tail_safe(in_wav: str, out_wav: str, tail_sec: float = 0.18):
    """Always keep a clean 0.18s buffer at the end so the final spoken word is NEVER clipped."""
    cmd = [
        "ffmpeg", "-y", "-i", str(in_wav),
        "-af", f"apad=pad_dur={tail_sec}",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
