#!/usr/bin/env python3
"""Index CC0 SFX packs in assets_cache/sfx/ into a keyword-searchable sfx_index.json.

- soundkit (Soundza, CC0): each registry/soundza/sounds/*.ts embeds its audio as a
  base64 data URI -> decoded to assets_cache/sfx/soundkit_audio/<name>.mp3
- kenney_ui (Kenney, CC0): .wav/.ogg files indexed in place.

Categories (whoosh, hit, boom, riser, click, pop, ...) are derived from file names /
titles so rhubarb_audio.py can pick real SFX by keyword.
"""
import base64, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SFX = ROOT / "assets_cache" / "sfx"
OUT_AUDIO = SFX / "soundkit_audio"

CATEGORIES = {
    "whoosh": ["whoosh", "swoosh", "swish", "sweep", "swipe", "woosh", "pass"],
    "hit": ["hit", "impact", "punch", "slam", "thump", "knock", "smack", "gavel"],
    "boom": ["boom", "drop", "sub", "bass", "explosion", "thud", "rumble"],
    "riser": ["riser", "rise", "build", "tension", "uplifter", "swell"],
    "click": ["click", "tap", "switch", "toggle", "tick", "select"],
    "pop": ["pop", "bubble", "plop", "blip"],
    "cash": ["cash", "coin", "register", "money", "ding", "chime", "bell"],
    "paper": ["paper", "page", "flip", "rustle", "scribble"],
    "stamp": ["stamp", "seal"],
    "music": ["bed", "loop", "music", "groove", "beat"],
}


def categorize(text: str) -> list[str]:
    t = text.lower()
    return sorted(c for c, kws in CATEGORIES.items() if any(k in t for k in kws))


def index_soundkit(entries: list) -> None:
    sounds_dir = SFX / "soundkit" / "registry" / "soundza" / "sounds"
    if not sounds_dir.exists():
        return
    OUT_AUDIO.mkdir(parents=True, exist_ok=True)
    for ts in sorted(sounds_dir.glob("*.ts")):
        txt = ts.read_text(encoding="utf-8", errors="ignore")
        name = re.search(r'name:\s*"([^"]+)"', txt)
        title = re.search(r'title:\s*"([^"]+)"', txt)
        src = re.search(r'src:\s*"data:audio/(\w+);base64,([^"]+)"', txt)
        dur = re.search(r"durationMs:\s*(\d+)", txt)
        loop = re.search(r"loop:\s*(true|false)", txt)
        dl = re.search(r'download:\s*"([^"]+)"', txt)
        if not (name and src):
            continue
        ext = "mp3" if src.group(1) in ("mpeg", "mp3") else src.group(1)
        dest = OUT_AUDIO / f"{name.group(1)}.{ext}"
        if not dest.exists():
            dest.write_bytes(base64.b64decode(src.group(2)))
        label = f"{name.group(1)} {title.group(1) if title else ''}"
        cats = categorize(label)
        if loop and loop.group(1) == "true" and "music" not in cats:
            cats.append("music")
        entries.append({
            "id": name.group(1), "pack": "soundkit", "license": "CC0-1.0",
            "path": str(dest.relative_to(ROOT)),
            "durationMs": int(dur.group(1)) if dur else None,
            "loop": bool(loop and loop.group(1) == "true"),
            "download": dl.group(1) if dl else None,
            "categories": cats, "keywords": label.lower().replace("-", " ").split(),
        })


def index_kenney(entries: list) -> None:
    base = SFX / "kenney_ui"
    for f in sorted(list(base.rglob("*.wav")) + list(base.rglob("*.ogg"))):
        if ".git" in f.parts:
            continue
        stem = re.sub(r"\d+$", "", f.stem)
        cats = categorize(stem) or ["click"]
        entries.append({
            "id": f"kenney_{f.stem}", "pack": "kenney_ui", "license": "CC0-1.0",
            "path": str(f.relative_to(ROOT)), "durationMs": None, "loop": False,
            "download": None, "categories": cats, "keywords": [stem.lower()],
        })


def main() -> None:
    entries: list = []
    index_soundkit(entries)
    index_kenney(entries)
    by_cat: dict = {}
    for e in entries:
        for c in e["categories"]:
            by_cat.setdefault(c, []).append(e["id"])
    out = SFX / "sfx_index.json"
    out.write_text(json.dumps({"count": len(entries), "byCategory": by_cat, "sounds": entries}, indent=1))
    print(f"Indexed {len(entries)} CC0 sounds -> {out.relative_to(ROOT)}")
    for c in sorted(by_cat):
        print(f"  {c:7s} {len(by_cat[c])}")


if __name__ == "__main__":
    main()
