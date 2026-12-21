# AGENTS.md — Cloud-Only YouTube Shorts Animation Factory (`shorts-factory`)

This repository is a 100% cloud-only 9:16 (`1080×1920`, `30 fps`) stylized 3D-inked YouTube Shorts animation pipeline starring our original character **Pip**. Everything runs headless inside the Linux cloud sandbox and delivers finished Shorts directly to Google Drive (`YT_SHORTS_READY`, folder ID `1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw`).

Before creating any episode, follow the visual, lighting, ink, camera, and pacing rules in [`.agents/skills/viral-3d-short/SKILL.md`](.agents/skills/viral-3d-short/SKILL.md).

---

## 1. Non-Negotiable Guardrails

- **Originality (Anti-Demonetization):** Always star **Pip** (oversized round glasses, bright mustard-yellow hoodie, 3.5-head proportions, 8 switchable expressions: `neutral`, `curious`, `smug`, `shocked`, `panicked`, `laughing`, `confused`, `deadpan`). Never copy third-party characters, scripts, or reference frames.
- **Lightweight `public/` (< 50 MB):** Never place large reference dumps, raw videos, or image corpora in `public/`. Only the active episode's lightweight `mix.wav` belongs in `public/episodes/EP###/`.
- **Visual QA Gate:** NEVER run a full MP4 render before generating and inspecting `episodes/EP###/qa_contact_sheet.png` (6 key frames in a `2×3` grid). Verify no blank frames, no camera wall clipping, visible `#0B0A0C` ink outlines, cool blue/purple shadows (never crushed black), and readable centered captions.
- **Zero Dead Air & -14 LUFS:** Always build audio through `scripts/build_audio.py` so silence is trimmed (`~3.7–4.0 words/sec`), word timings + lip-sync envelopes are generated, SFX + ducked bed are mixed, and final loudness hits `-14 LUFS`.

---

## 2. Exact Episode Folder Layout

Every episode lives under `episodes/EP###/` (zero-padded 3-digit ID, e.g. `episodes/EP001/`):

```text
episodes/
└── EP###/
    ├── script.json             # Authoring input: narration text, world/mood, cameraKeys, expressionBeats, sfxCues
    ├── words.json              # Auto-generated word-level timestamps synced to trimmed voice
    ├── voice_trimmed.wav       # Auto-generated silence-trimmed voice stem
    ├── mix.wav                 # Auto-generated -14 LUFS stereo mix (voice + procedural SFX + ducked bed)
    ├── episode.json            # Auto-generated Remotion --props payload (includes 30fps mouthEnvelope)
    ├── qa_frames/              # 6 key still PNGs rendered at 0.5x scale
    ├── qa_contact_sheet.png    # 2x3 visual QA contact sheet (MUST inspect before full render)
    ├── EP###_FINAL.mp4         # Final 1080x1920 30fps H.264 + AAC 48kHz MP4
    └── EP###_POST_THIS.txt     # Ready-to-copy YouTube Shorts Title, Description, Hashtags, and Pinned Comment
```

### World & Mood Presets
- `world`: `"street"` (colorful inked European townhouses, trees, lampposts) | `"room"` (cozy studio desk & shelves) | `"plaza"`
- `mood`: `"day"` (warm sunlit key + cool blue/violet shadows) | `"golden"` (sunset peach key + violet shadows) | `"night"` (moonlit navy + warm glowing windows)

---

## 3. One-Prompt Production Commands (Run in Order)

Replace `EP###` with the episode ID (for example `EP001`).

### Step A — Generate Voice, Word Timestamps, Lip-Sync Envelope & Procedural SFX
```bash
python3 scripts/build_audio.py --episode episodes/EP###
```
- Tries local Kokoro ONNX TTS first (if weights are cached in `.cache/kokoro/`); otherwise uses Edge-TTS lively neural voice (`+10%` rate, `+3Hz` pitch).
- Trims dead air with `ffmpeg silenceremove`, aligns word timestamps (`words.json`), extracts 30 fps `mouthEnvelope`, synthesizes royalty-free SFX (`whoosh`, `pop`, `impact`, `riser`) + ducked background bed, normalizes to `-14 LUFS`, and writes `episode.json`.

### Step B — Run Automated 2×3 Visual QA Contact Sheet Check
```bash
node scripts/qa_check.mjs --episode episodes/EP###
```
- Checks `public/` is `< 50 MB`, renders 6 evenly spaced key frames (`--gl=swangle`), stitches `episodes/EP###/qa_contact_sheet.png`, runs automated brightness/ink/blank-frame telemetry, and cleans temporary Remotion bundles.
- **Inspect `episodes/EP###/qa_contact_sheet.png` visually** before running Step C!

### Step C — Render Final 1080×1920 30fps MP4 (`--gl=swangle` + Temp Cleanup)
```bash
node scripts/render_episode.mjs --episode episodes/EP###
```
- Runs `npx remotion render src/index.ts ShortEpisode ... --codec=h264 --pixel-format=yuv420p --crf=18 --gl=swangle --concurrency=1 --timeout=90000` (or pass `--out CustomName.mp4` to override the output filename).
- Muxes `episodes/EP###/mix.wav` cleanly via `ffmpeg -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -movflags +faststart`.
- Verifies final video + audio streams via `ffprobe` and purges `/tmp/remotion-webpack-bundle-*` and `/tmp/puppeteer_dev_chrome_profile-*`.

### Step D — Upload Deliverables to Google Drive (`YT_SHORTS_READY`)
```bash
bash scripts/upload_gdrive.sh \
  episodes/EP###/EP###_FINAL.mp4 \
  episodes/EP###/EP###_POST_THIS.txt \
  1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw
```
Or call the connected `gdrive` plugin CLI directly:
```bash
gdrive mutate upload episodes/EP###/EP###_FINAL.mp4 --parent 1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw --mime-type "video/mp4"
gdrive mutate upload episodes/EP###/EP###_POST_THIS.txt --parent 1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw --mime-type "text/plain"
gdrive readonly ls 1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw
```

---

## 4. Fast Future Episode Prompt Template

To ship a brand-new episode in one prompt, simply ask:
> "Create `EP001` about [topic]. Write `episodes/EP001/script.json` and `episodes/EP001/EP001_POST_THIS.txt`, run `build_audio.py`, run `qa_check.mjs` and inspect the contact sheet, render `EP001_FINAL.mp4`, and upload both files to `YT_SHORTS_READY`."
