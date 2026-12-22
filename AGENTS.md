# AGENTS.md — Cloud-Only YouTube Shorts Animation Factory (`shorts-factory`)

This repository is a 100% cloud-only 9:16 (`1080×1920`, `30 fps`) stylized 3D-inked YouTube Shorts animation pipeline starring our original character **Pip**. Everything runs headless inside the Linux cloud sandbox and delivers finished Shorts directly to Google Drive (`YT_SHORTS_READY`, folder ID `1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw`).

Before creating any episode, follow the visual, lighting, ink, camera, and pacing rules in [`.agents/skills/viral-3d-short/SKILL.md`](.agents/skills/viral-3d-short/SKILL.md).

---

## 1. Non-Negotiable Production Standards (Inherited by Every Episode)

- **Originality (Anti-Demonetization):** Always star **Pip** (oversized round glasses, bright mustard-yellow hoodie, 3.5-head proportions, 8 switchable expressions: `neutral`, `curious`, `smug`, `shocked`, `panicked`, `laughing`, `confused`, `deadpan`, plus seated pose & hand-held inked props). Never copy third-party characters, scripts, or reference frames.
- **Zero Muddy Vignette / Clean High-Contrast Lighting:** Never apply heavy grey radial spotlight/vignette overlays over 3D scenes. Use warm directional key light + cool blue/purple cast shadows (`#3F467A` / `#202B58`, never pure `#000000` or muddy brown) and shift smoothly to deep night-blue detective lighting with warm spotlight accents at story pivots ("You see...").
- **Crisp Pip 2D Billboard Cutout:** Pip renders with `transparent: true`, `alphaTest: 0.14`, `depthWrite: true`, `fog: false` (ZERO faint grey rectangular artifact behind torso/shoulder), grounded ONLY by a soft feathered floor contact shadow.
- **Procedural Hand-Painted 3D Textures:** Every 3D surface uses lightweight cached Canvas2D textures (`src/world/textures.ts`: `plaster`, `brick`, `airport_tile`, `brushed_metal`, `wood`, `cobblestone`, `corkboard`, `leather`, `carpet`, `globe_map`). Keep `public/` **under 50 MB** (only the active episode's `mix.wav`).
- **Smooth Camera Grammar (Zero Teleport Flips):** Use `23`-frame `easeInOutCubic` glides with subtle `~10°` 3D orbital parallax drift during glides and slow push-in + gentle drift during holds; for location jumps, use fast intentional `whip_left` / `whip_right` / `zoom_in` transitions synced to a `whoosh` SFX — never a broken 180° snap.
- **YouTube Shorts Safe-Zone Captions:** Positioned at **`22%` from bottom** (clear of Pip's mouth and hoodie chest), horizontally clear of the right `15%` Shorts UI buttons. Display `1–2` bold uppercase words with thick `#0B0A0C` outline, highlighting the currently spoken word in bright mustard-yellow (`#FFD43B`) with a `1.08×` spring pop.
- **Zero Dead Air + Pro Audio Mix (`-14 LUFS`):**
  - Total duration MUST equal exact trimmed voiceover duration + **`0.25s`** tail (zero silent endings).
  - Target `~3.7–4.0 words/sec`, aggressively clamping pauses longer than `0.12s`.
  - Background bed: warm sneaky storytelling pluck/marimba rhythm ducked strictly to **`-20 dB`** under speech, with a **`0.35s` dramatic music duck** right before the `"You see"` pivot beat (`musicPivotTime`).
  - Procedural SFX synced to word timestamps (`whoosh`, `pop`, `cash`, `paper`, `stamp`, `impact`, `riser`).
- **Mandatory Visual QA Gate:** NEVER run a full MP4 render before generating and visually inspecting `episodes/EP###/qa_contact_sheet.png` (`2×4` beat grid for full Shorts, `2×3` for tests). Verify zero grey vignette, zero billboard artifact, visible ink outlines + painted textures, lighting story shift, and safe-zone captions.

---

## 2. Exact Episode Folder Layout

Every episode lives under `episodes/EP###/` (zero-padded 3-digit ID, e.g. `episodes/EP001/`):

```text
episodes/
└── EP###/
    ├── script.json             # Narration text, world/mood, sceneBeats, moodBeats, cameraKeys, expressionBeats, sfxCues, qaFrames
    ├── words.json              # Auto-generated word-level timestamps locked to trimmed voice
    ├── voice_trimmed.wav       # Auto-generated pause-trimmed voice stem (<=0.12s pauses)
    ├── mix.wav                 # Auto-generated -14 LUFS stereo mix (voice + SFX + -20 dB ducked storytelling bed)
    ├── episode.json            # Auto-generated Remotion --props payload (includes 30fps mouthEnvelope)
    ├── qa_frames/              # Key still PNGs rendered at 0.5x scale
    ├── qa_contact_sheet.png    # 2x4 (or 2x3) visual QA contact sheet (MUST inspect before full render)
    ├── EP###_FINAL.mp4         # Final 1080x1920 30fps H.264 + AAC 48kHz MP4
    └── EP###_POST_THIS.txt     # YouTube Shorts Title, Description, Pinned Comment, and Best Thumbnail Timestamp
```

---

## 3. One-Prompt Production Commands (Run in Order)

Replace `EP###` with the episode ID (for example `EP001`).

### Step A — Generate Voice, Word Timestamps, Lip-Sync Envelope & Pro SFX Mix
```bash
python3 scripts/build_audio.py --episode episodes/EP###
# Pass --reuse-voice after locking narration to re-mix SFX/timing edits cleanly:
python3 scripts/build_audio.py --episode episodes/EP### --reuse-voice
```

### Step B — Run Automated `2×4` Visual QA Contact Sheet Check
```bash
node scripts/qa_check.mjs --episode episodes/EP###
```
- Checks `public/` is `< 50 MB`, pre-bundles once, renders all 8 beat frames (`qaFrames` in `script.json`) into `episodes/EP###/qa_contact_sheet.png`, runs pixel telemetry, and cleans `/tmp`.
- **Inspect `episodes/EP###/qa_contact_sheet.png` visually** before running Step C!

### Step C — Render Final 1080×1920 30fps MP4 (`--gl=swangle` + Temp Cleanup)
```bash
node scripts/render_episode.mjs --episode episodes/EP###
```
- Renders `ShortEpisode` at `1080×1920` 30fps (`--codec=h264 --pixel-format=yuv420p --crf=18 --gl=swangle`), muxes `mix.wav` cleanly (`-map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -movflags +faststart`), verifies streams via `ffprobe`, and cleans `/tmp` caches.

### Step D — Upload Deliverables to Google Drive (`YT_SHORTS_READY`)
```bash
bash scripts/upload_gdrive.sh \
  episodes/EP###/EP###_FINAL.mp4 \
  episodes/EP###/EP###_POST_THIS.txt \
  1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw
```

---

## 4. Zero-Code JSON Episode Runner (EP002+)

Drop an `episodes/EP###/episode.json` defining `script`, `title`, `description`, `pinnedComment`, and `beats` (`beatText`, `locationPreset`, `lighting: "warm" | "sunset" | "nightBlue"`, `pipExpression`, `pipProp`, `signTop`, `badgePopup`, `extraCharacter`, `sfx`) using any built-in 3D room (`street`, `office`, `courtroom`, `bank`, `airport`, `cafe`, `stage`, `nightDesk`, `mapGlobe`), then run one line:

```bash
node scripts/run_json_episode.mjs EP###
```

---

## 5. Fast Future Episode Prompt Template

To ship a brand-new episode in one prompt, simply ask:
> "Write `episodes/EP002/episode.json` about [topic] using our reusable `locationPreset` rooms and run `node scripts/run_json_episode.mjs EP002`."

---

## 6. True Cinematic 3D Blender Engine (`blender_engine/`)

Upgrades `shorts-factory` from 2.5D billboards to **True 3D stylized characters & environments** rendered 100% headless inside the Linux cloud sandbox (following [`.agents/skills/viral-3d-short/3d_style_bible.md`](.agents/skills/viral-3d-short/3d_style_bible.md)).

- **Render Engine:** Headless `Blender 4.0.2` (`BLENDER_EEVEE` under `xvfb-run -a` with Mesa `llvmpipe`), parallelized across 4 CPU workers, sharply upscaled via `ffmpeg` `lanczos` to `1080×1920` `30 fps` H.264 + AAC `192k` `48 kHz` stereo. *(Note: `google-colab-cli` requires an OS keyring backend & interactive PKCE OAuth stdin, so Sandbox Headless Blender is the default hands-free cloud path.)*
- **Reusable Modules (`blender_engine/`):**
  - `materials.py` — Blender 4.0 PBR material helpers (matte/satin shading, crisp speculars, procedural wood/stone bump, emissive practicals).
  - `pip_3d.py` — True 3D Pip rig (mustard-yellow capsule hoodie, hood collar, drawstrings, navy pants, charcoal hair tuft, glossy round black-rimmed glasses, 7 expressions, 30 fps mouth sync, thin articulated limbs).
  - `characters_3d.py` — Distinct 3D supporting cast (never clone generic blue dummies).
  - `camera_and_lighting.py` — 9:16 DOF camera, `warm_day` / `warm_sunset` / `moody_dim` / `night_blue` presets, smooth 1-job-per-shot moves & impact shake.
  - `props_3d.py` — Procedural 3D hero props & sets (ZERO floating PowerPoint banners).
  - `audio_and_captions.py` — Phonetic TTS overrides (e.g. `"Jeanne Calment"` → `"Zhan Cal-mahn"` for TTS only while keeping captions spelled `"JEANNE CALMENT"`), `-20 dB` bed with `0.35s` pivot drop, synced SFX + gavel slam, `-14 LUFS`, and bold uppercase `.ass` captions (~23% from bottom, `#FFD43B` active highlight).
  - `render_ep002.py` — Episode shot builder.

### One-Command True-3D Workflow
```bash
# 1. Generate phonetic TTS audio, -14 LUFS mix, shot timings & ASS captions
python3 scripts/render_3d_episode.py --episode episodes/EP002 --audio-only

# 2. Mandatory 2x4 Visual QA Contact Sheet (inspect before full render!)
python3 scripts/render_3d_episode.py --episode episodes/EP002 --qa-only

# 3. Full Parallel 3D Render -> 1080x1920 MP4 + Burned Captions + FFprobe Verify
python3 scripts/render_3d_episode.py --episode episodes/EP002 --full --workers 4

# 4. Upload to Google Drive (YT_SHORTS_READY)
bash scripts/upload_gdrive.sh \
  episodes/EP002/EP002_3D_FINAL.mp4 \
  episodes/EP002/EP002_POST_THIS.txt \
  1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw
```

---

## 7. Permanent Channel Studio Standard (`Pip's Files` — EP003+)

Every future episode MUST follow these 4 locked channel upgrades:

1. **Blender 4.2.5 LTS Cycles + OpenImageDenoise + AgX High Contrast + Soft AREA Lights + Crisp 2.5D Pip:**
   - Renderer: Official headless Blender 4.2.5 LTS (`CYCLES`, CPU, `OPENIMAGEDENOISE`, `RGB_ALBEDO_NORMAL`, `AgX` / `AgX - High Contrast`, `32` adaptive samples at `0.05` threshold, Fast GI Ambient Occlusion enabled, `720×1280` upscaled sharply to `1080×1920` via `ffmpeg lanczos`).
   - Lighting: Large soft `AREA` key lights (warm golden key for setups; deep night-blue world + single warm soft-edged overhead spotlight cone for `"You see..."` pivots) + cool blue-purple fill/rim lighting. Never harsh point/sun glare.
   - Materials: Matte/satin stylized PBR (`roughness 0.55–0.85`, zero plastic glare, clean elongated noise wood grain without harsh wavy stripes, Fresnel `rim_glow_hex` for planetary halos).
   - Character: Crisp 2×-supersampled 2D inked **Pip** (`blender_engine/pip_2d_card.py`) mounted on an alpha-clipped (`alpha > 0.15`), lit 3D card (`Principled BSDF`, `roughness = 0.90`, `Specular = 0.08`) so real 3D lights illuminate him AND he casts true soft 3D shadows with ZERO rectangular border artifact.
2. **Locked Channel Narrator Voice (`config/channel_voice.json` — Mandatory Forever):**
   - Locked from **EP002 v1** (commit `ee86f45f`, JSON/Remotion build prior to Blender rewrite):
     - Engine: `edge-tts`
     - Voice ID: **`en-US-AndrewMultilingualNeural`**
     - Speaking Rate: **`"+18%"`**
     - Pitch: **`"+3Hz"`**
     - Tempo (`atempo`): **`1.05`**
     - Pause clamp: **`maxPauseSeconds: 0.10`**
     - Seamless loop tail: **`tailSeconds: 0.05`**
   - Both `scripts/build_audio.py` and `blender_engine/audio_and_captions.py` read `config/channel_voice.json` automatically so every episode shares one unmistakable voice forever.
3. **Bold Upper-Third 2D Graphic Callout Text (ZERO PowerPoint Boxes):**
   - Composite crisp bold uppercase ASS callout text directly over the video (`12%–26%` from top edge, clear of Pip's face and clear of the `22%`-from-bottom captions), white / mustard-yellow `#FFD43B` / alert-red `#FF4D4D` / bright green / cyan with thick `#0B0A0C` outline + soft drop shadow, `BorderStyle=1` (NO rectangular PowerPoint boxes!), animating in with a crisp **6-frame spring pop** synced to spoken words.
4. **Strict Pacing Law (1 Scene Per Sentence + Max 3.5–4.0s Per Angle):**
   - EVERY new sentence MUST trigger a brand-new scene or distinct 3D set.
   - NO camera angle may hold longer than **`3.5–4.0s`**. Split longer sentences with an intentional mid-sentence camera angle cut (e.g., wide establishing → tight close-up reaction) synced to the audio beat.
   - Keep foreground 3D props clear of Pip's face at all times.

---

## 8. Studio Toolchain & Modular Puppet Stack (EP003+)

- **Headless Blender 4.2.5 LTS:** `tools_bin/blender/blender` (outside git; e.g. `tools_bin/blender/blender -b --python ...`). Rhubarb Lip Sync 1.14.0: `tools_bin/rhubarb/rhubarb`.
- **Never scan/commit binaries:** `assets_cache/`, `tools_bin/`, `third_party/`, `out/` and `*.glb/gltf/hdr/exr/wav/mp3/mp4/png/jpg` are in `.gitignore` + `.antigravityignore`.
- **Asset caches:** HDRIs `assets_cache/hdris/`, CC0 SFX `assets_cache/sfx/` (`python3 scripts/index_sfx.py` -> `sfx_index.json`), puppet parts `assets_cache/pip_parts/` (`python3 scripts/generate_pip_parts.py`).
- **The 4 core modules (`blender_engine/`):**
  1. `assets_downloader.py` — Poly Haven HDRI/glTF + ambientCG CC0 fetchers, `import_glb_normalized`.
  2. `lookdev_studio.py` — Cycles+OIDN+AgX High Contrast, HDRI world, soft AREA key/rim lights.
  3. `rhubarb_audio.py` — Rhubarb lip-sync, locked voice loader, side voices, caption de-overlap, safe tail pad.
  4. `pip_puppet_25d.py` — alpha-clipped (`alpha > 0.15`) lit Pip cutout plane, damped-spring move, idle bounce.
- **Animation craft:** see `.agents/skills/viral-3d-short/ANIMATION_CRAFT.md`.
