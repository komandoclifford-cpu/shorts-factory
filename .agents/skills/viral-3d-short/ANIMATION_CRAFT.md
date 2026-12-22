# ANIMATION_CRAFT.md — Lean Pro Animation Rules for Pip's Files

Distilled (not copied) from the method in
[remi-kailli/blender-procedural-animation-skill](https://github.com/remi-kailli/blender-procedural-animation-skill)
and adapted to our 30 fps 9:16 Pip pipeline. These are working defaults; any number may be re-tuned per
shot only if you can show a frame-level reason.

## 1. Golden Poses (gate BEFORE animating a beat)
- Intent reads in **1 second with the sound off**.
- One clear **line of action**; gesture still reads as a **black silhouette** (negative space between arms/body).
- **No twinning:** limbs differ, shoulders and hips counter-tilted.
- Balance sits over the supporting foot; push the pose **20–30 % past natural**.
- Pip's expression matches the spoken word (`expressionBeats`), hands/props validated, no tangents with set edges.
- Hold each golden pose **≥ 0.3 s (≥ 9 frames @ 30 fps)**; accents land **1–2 frames before** the stressed syllable.

## 2. Timing, Anticipation & Arcs (30 fps)
- Fast action **4–6 f**, normal **8–12 f**, slow **15–24 f** (our camera glides stay at 23 f `easeInOutCubic`).
- **Anticipation:** 3–6 f counter-move before every main action; never straddle a cut.
- **Slow in / slow out:** cluster keys near extremes; snappy gestures cover ~70 % of travel in the first third.
- **Squash & stretch:** −6…−10 % on anticipation/landing, +4…+9 % on push-off, volume preserved.
- **Arcs:** project hand/head paths into the shot camera; add a passing key if slerp makes a straight line.

## 3. Follow-Through: Damped-Spring Overlap
- Offset secondary parts behind the driver: **elbow +2 f, wrist/hand +4 f**, hood strings / hair tuft +4…+6 f.
- Use damped springs with **different frequencies** per part (head, body, hands, props) — never one uniform wobble.
  ```python
  # critically-ish damped follow: x' += (k*(target - x) - c*v)  per frame
  def spring(target, x, v, k=0.22, c=0.55): v += k*(target-x) - c*v; return x+v, v
  ```
- Preserve deliberate holds and silences: continuous overlap erases decisions and adds jitter.
- Do NOT spring a contact/support (feet on floor, hand on desk) — lock it first.

## 4. Readability: Warm Hero vs Cool Background
- **Pip is the most contrasted element in frame**: warm mustard key on Pip, cool blue/purple (`#3F467A` / `#202B58`)
  fill and shadow on the set. Never pure `#000000` shadows.
- Build a **value hierarchy**: hero brightest/most saturated, midground subdued, background lowest contrast.
- Keep foreground props out of Pip's face in **camera projection**, not just in world distance.
- Emission/bloom/haze never replace geometry or material detail — judge frames with post OFF first.
- Diagnose "plastic" materials in order: silhouette/scale → repetition → contacts → roughness/specular → texture.
- Compare view transforms (AgX vs AgX High Contrast) on the SAME frame before locking; re-balance exposure.

## 5. Contact Checking
- Zero interpenetration; contacts within **0–5 mm** (feet on floor, hands on props, chair seat).
- Every grounded object/character has a soft contact shadow — no floating.
- Hands on a moving prop are parented in the **prop's frame** and follow its motion.
- Inspect neighbouring frames at impacts and pose switches; check runs/jumps on a sheet of
  **consecutive** cropped frames (ffmpeg `select` + `crop` + `tile`), not sparse thumbnails.
- Imported CC0 glTF props: normalize height, ground base at Z=0 (`import_glb_normalized`) before staging.

## 6. Compositor Finishing (per frame, subtle)
- Order: lens (slight softness, faint wide highlight bloom, warm halation on strong highlights) → light grain.
- **No heavy vignette** (channel rule: zero muddy grey radial overlays).
- Grade: soft highlight shoulder, slightly cool shadows, gently compressed saturation; keep Pip's mustard `#FFD43B` clean.
- Compare exposure, saturation, sharpness and grain across shots for continuity.
- Text held across a cut keeps font, size and anchor; inspect frames just before/after each cut in the encoded MP4.
- Frame count = fps × duration exactly (30 fps); never stretch a short render to fill time.
- Voice-alone feels bare: time SFX (whoosh/hit/riser/click from `assets_cache/sfx/sfx_index.json`) to action frames.

## 7. Delivery Verification
- Re-read final metadata (1080×1920, 30 fps, duration, H.264 + AAC 48 kHz stereo, `+faststart`).
- Decode the whole file once; decoded frame count must equal the contract.
- Pick render samples by measurement: compare 1:1 crops at 2–3 sample counts, keep the lowest with no visible diff.
