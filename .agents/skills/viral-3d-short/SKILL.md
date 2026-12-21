---
name: viral-3d-short
description: Visual, lighting, outline, camera, character, and audio pacing math for our cloud-only 9:16 3D-inked YouTube Shorts animation factory starring our original character Pip.
---

# Viral 3D Inked Short — Style & Camera Math

Measured engineering rules for 1080×1920, 30 fps vertical Shorts combining a 100% original flat-shaded 2D canvas/SVG character rig (**Pip**) standing inside a stylized low-poly inked 3D world rendered via Remotion + Three.js (`@remotion/three`).

---

## 1. Format & Pacing

- **Canvas:** `1080×1920` (9:16), `30 fps`, H.264 MP4 (`yuv420p`), no film grain (grain inflates bitrate without improving mobile legibility).
- **Voice Start:** Narration begins within frames `1–4` (zero intro logo, zero dead air, zero outro card).
- **Speaking Rate:** `3.5–4.0 words/sec` (target `~3.7–3.9 wps`). Trim inter-word silences aggressively via `ffmpeg` so pauses `> 0.25 s` total `< 1 s` per minute.
- **Loudness & Mix:**
  - Integrated loudness: **`-14 LUFS`** (`LRA ~2.4–4.0 LU`, true peak `-1.0 dBTP`).
  - Background music bed: subtle, ducked `~12–16 dB` under active voice (or `-18 dB` gentle bed).
  - Synthesized SFX (whooshes, pops, impacts, risers): `-6 dB` to `-9 dB` relative to voice, timed `0–3 frames` before the visual/word beat.
- **Captions:** Centered 1–2 word bursts at a time in lower-middle safe zone (`~64–74%` from top), bold uppercase/clean sans-serif white fill (`#FFFFFF`), thick near-black outline (`#0B0A0C`) + subtle drop shadow, hard word-accurate swaps driven by `words.json`.

---

## 2. Ink Outline Rules

- **World Ink (3D geometry):**
  - Color: near-black **`#0B0A0C`** (never muddy grey; subtle distance fog tint only past `60 m`).
  - Target silhouette width at `1080×1920`: **`~3.0–4.5 px`** near (`6 m`) tapering gently to **`~2.2–3.3 px`** far (`90 m`), scaled proportionally by `outputHeight / 1920`.
  - Crease lines (roof eaves, architectural edges `> 35°–50°`): **`0.65–0.80×`** silhouette width.
  - Ink share of frame area: **`~1.8–3.0%`** (crisp cartoon definition without heavy black clutter).
  - **Character Isolation:** 2D character planes never receive world-ink outlines (they draw their own clean ink contour so no rectangular plane border ever appears).
- **Character Ink (Pip 2D rig):**
  - Ink color: deep near-black charcoal-ink **`#16121C`** (not flat `#000000` washout, still crisp high contrast).
  - Outer head/body contour width: **`~5.0–5.9%`** of head width `W`, slightly heavier (`~1.2–1.5×`) along the bottom/shadow side.
  - Inner detail lines (brows, mouth, hoodie seam): **`0.6–0.8×`** of outer contour.
  - Stick limbs: **`0.055–0.075 × W`** stroke width with rounded ink-dot hands (`~0.11 W`).

---

## 3. Lighting, Shadows & Color Math (No Pure Black, No Muddy Brown)

- **No Crushed Blacks:** Non-ink 5th-percentile luminance `Y' p5 ≈ 0.20–0.24` (day) and `0.18–0.21` (golden). Non-ink median luminance `Y' p50 ≈ 0.52–0.58`. Lit chroma `C* p90 ≈ 50–55` (vibrant, storybook-clean surfaces).
- **Two-Tone Stylized Key + Cool Shadow Split:**
  - **Daylight Preset:**
    - Camera-relative warm directional key light: azimuth `~75°`, elevation `~48°`, warm tint `#FFF3E0` (linear lit multiplier `[1.52, 1.45, 1.30]`).
    - Cool blue-violet shadow color: `#4A4E78` / linear shade multiplier `[0.32, 0.31, 0.42]` + cool shadow lift `[0.05, 0.06, 0.12]`. Never grey-brown or `#000000`.
    - Sky gradient: deep cerulean top `#3E7FD2` → bright sky horizon `#B8D0EC`.
    - Distance fog: matches horizon `#B8D0EC`, linear `25 m → 260 m`.
  - **Golden Hour Preset:**
    - Warm low-angle key: `#FFB36B` (azimuth `~15°`, elevation `~12°`).
    - Violet-blue shadows: `#444380` (Lab `b* < 0`, never muddy brown `b* > 0`).
    - Sky gradient: `#6A4F8C` top → `#FFD08A` peach horizon.
- **Character Lighting Integration:**
  - Character plane is subtly lit/tinted by the scene preset (warm daylight face `~0.93` luma, soft cool lavender shadow crescent `×(0.92, 0.90, 0.96)` on the away-from-sun side) and casts a grounded contact shadow blob beneath its feet.

---

## 4. Camera Grammar (23-Frame Eased Glides)

- **Minimal Hard Cuts:** Prefer continuous camera movement (`0–1` hard cuts per minute; use smooth glides or 6–8 frame crossfades for location jumps).
- **23-Frame Smootherstep Glides:**
  - Camera transitions between beats use symmetric Ken Perlin **smootherstep** `6t⁵ − 15t⁴ + 10t³` over **`~23 frames`** (range `18–32 f`, ~10 f ease-in + ~10 f ease-out).
  - Median peak screen speed: `~14–22 px/f` at `1080p` (never jarring 3-frame snaps).
- **No Dead Static Holds:**
  - Every hold creeps smoothly forward with a subtle push-in (**`0.15–0.35% / frame`**, accelerating to **`0.5–0.6% / frame`** on punch words) so QA never flags frozen spans (`≥ 12 f`).
  - Zero handheld sine-wave wobble/float.
- **Dramatic Accents:**
  - Subtle Dutch roll tilts: `3.5°–4.6°` smoothed over `~18 frames`.
  - Impact kicks: alternating-sign (`15 Hz`) decaying shake over **`6–7 frames`**.
- **Sight-Line Safety:** Keep camera clearance `≥ 2.0 m` from foreground props and never clip walls/buildings.

---

## 5. Depth of Field (Shallow Background Separation)

- Apply subtle background blur on close-ups and medium shots (~1/3 of screen time), keeping establishing wide shots crisp.
- Thin-lens CoC target at `1080×1920`: `cInf = 8–14 px` (focus locked on Pip's eyes), saturating smoothly beyond `3×` focus distance while keeping foreground character edges razor sharp (no halo bleed).
- Atmospheric depth cues (horizon-matched fog + muted distant contrast) reinforce foreground pop even under software WebGL (`--gl=swangle`).

---

## 6. Character Proportions & Acting ("Pip")

- **Proportions:** **`3.5` head-heights** tall (`head = 1.0 HH`, `hoodie torso = 1.1 HH`, `legs = 1.4 HH`), standing in a slight A-stance (`feet ~0.45 W` apart).
- **Animation on Ones (`30 fps`):** No artificial line boil or idle jitter.
- **Blinks:** Every `0.8–2.2 s`, shaped over `4 frames` (`half → shut → shut → half`), plus an automatic blink on major expression switches.
- **Lip Sync:** Driven directly by audio RMS amplitude + active word timing from `words.json` (`closed / small / mid / wide` mouth shapes).
- **Acting Lead:** Visual expression changes and prop reactions land `0–3 frames` before their spoken trigger word.

---

## 7. Cloud Sandbox Discipline

- Keep `public/` **under 50 MB** (procedural canvas textures, lightweight episode audio only — never store raw video corpora or massive reference frame dumps in `public/`).
- Always clean Remotion temporary webpack/Chrome profile caches after renders.
- Run `scripts/qa_check.mjs` (6-frame `2×3` contact sheet) and inspect before any full MP4 render.
