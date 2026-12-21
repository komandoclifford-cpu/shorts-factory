# 3D Cinematic Style Bible (`shorts-factory`)

Technical 3D craft standards distilled from reference study for true cinematic 9:16 (`1080×1920`, `30 fps`) storytelling Shorts rendered headless in Blender.

> **STRICT ORIGINALITY RULE:** Never copy reference characters, outfits, historical era, props, or story beats. Our hero is always **Pip** — our original stylized 3D mascot (bright mustard-yellow hoodie `#F5B82E`, oversized round black-rimmed glasses, dark charcoal hair tuft, expressive 3D face).

---

## 1. True 3D Form & Surface Shading (No Flat Cutouts)

- **3D Capsule/Pill Body Volume:** Characters use smooth, subdivided rounded 3D capsule/pill torsos and slightly sculpted rounded heads (never flat 2D billboard cards or raw rectangular boxes).
- **Soft Gradient Shading:** Principled BSDF materials with controlled satin/matte roughness (`0.42–0.65`) and subtle sheen (`0.15–0.35`) so every curved surface catches a bright lit cheek, a smooth terminator gradient, and a cool shadow side.
- **Crisp Specular Accents:** Glasses frames (`roughness: 0.18`), brass keys/trophies (`metallic: 0.92, roughness: 0.22`), wood polish (`roughness: 0.32`), and glossy eye catchlights catch crisp pinpoint highlights that scream *real 3D*.
- **Articulated Thin Limbs:** Slim rounded 3D cylinder limbs with shoulder/elbow/knee bends and rounded sphere hands/shoes connect firmly to the capsule torso and interact directly with 3D props (holding deeds, signing pens, waving, burying in checks).
- **Ground Contact Shadows & AO:** Every character, chair, table, stack of bills, and prop sits flush at `z = 0` (or exact support top surface) and casts a grounded soft contact shadow + ambient occlusion crevice darkening — zero floating silhouettes.
- **Subtle Surface Realism:** Floors and architectural surfaces use procedural bump/roughness/color variation (wood grain planks, limestone blocks, cobblestone seams, woven rug patterns, brushed metal) so specular light grazes across real-feeling geometry.

---

## 2. Lighting Architecture (Warm Key + Cool Shadow + Rim Separation)

- **One Strong Directional Side Key Light:** Position the primary warm key light at roughly `45°–70°` azimuth off-camera-axis and `25°–45°` elevation so one side of every 3D capsule/head glows warm while the far side falls cleanly into shadow.
  - Warm Day Key: `#FFE8C2` (crisp afternoon sunlight).
  - Sunset Key: `#FFAC5E` (rich golden-amber low angle).
  - Dim Moody Accent: `#FFD296` tight practical desk lamp/spot against dark slate bounce.
- **Cool Shadow Fill (Never Pure Black, Never Muddy Brown):** Pair every warm key with a gentler cool blue-violet fill / world ambient (`#283B63` – `#4A5E8A`) so shadow creases read rich, dimensional, and atmospheric.
- **Soft Back/Edge Rim Light:** Add a subtle cool or warm rim light (`45°–60°` behind the subject, opposite the key) to trace a crisp glowing halo along curved hoodie shoulders, hair, glasses, and hero props so the foreground separates instantly from darker backgrounds.
- **Practical Emissive Pools & Bloom:** Lanterns, candles, desk lamps, glowing house deeds, and dramatic spotlights use emissive shaders + subtle warm local point/spot lights with gentle glare/bloom for rich depth and eye guidance.
- **Deep Night-Blue Story Pivot ("You see..."):** At the reveal beat, transition cleanly into a deep night-blue world ambient (`#0A1633` – `#14264D`) with cool blue-slate shadows and **one dramatic golden spotlight beam** (`#FFD27A`) carving out the hero subject or trophy.

---

## 3. True 3D Cinematography (Zero Flat Stage Shots)

- **9:16 Vertical Depth & Leading Lines:** Use perspective lines (streets, balconies, desks, floor rugs, ceiling beams, staircases) radiating into Z-depth so the narrow vertical frame feels vast and cinematic.
- **Varied Camera Angles Across Every Beat:**
  - **Low-Angle Hero Shots:** Camera below chest height tilting slightly upward to make buildings, contracts, towering cakes, and characters feel imposing.
  - **Over-the-Shoulder (OTS):** Frame foreground shoulder/props softly out of focus while locking sharp focus on the action (signing a contract, reading a deed).
  - **Tight Hero Prop Close-Ups:** Macro-style focus on 3D banknotes, miniature apartments, smoking calculators, gleaming trophies, and slamming gavels.
  - **Dynamic Crane / Vertical Reveals:** Rising tilt/crane shots built specifically for 9:16 vertical storytelling (e.g., stacking multi-tier birthday cake, rising bar graph punching through a ceiling).
  - **Two-Shot Z-Depth Staging:** Place secondary characters at distinctly different depths and scales so both read cleanly without crowding.
- **One Job Per Shot:** Each shot performs ONE smooth, purposeful camera move:
  - Slow push-in (`10–18%` closer over the shot)
  - Gentle orbital arc (`~12°–18°` around the hero subject)
  - Smooth vertical crane tilt
  - Intentional decayed impact shake (`15 Hz`, `6–8 frames`) strictly on heavy physical hits (gavel slam).
- **Real Depth of Field (DOF):** Enable thin-lens camera DOF (`aperture_fstop: 2.8–4.0` on close-ups/mediums, `5.6` on establishing shots) focused tightly on the active hero character or prop so distant backgrounds blur softly and the foreground pops.
- **ZERO Floating PowerPoint Banners:** Never slap floating rectangular text cards, slides, or flat UI banners into the 3D scene. Communicate facts strictly through **3D diegetic objects** (extruded 3D numbers like `95`, `100`, `110`, trophy plaques, bar graphs, contract seals) plus the clean bottom-safe-zone captions.

---

## 4. Foreground/Background Value Hierarchy

- Keep background architecture and sky/walls **15–35% darker or softer in contrast** than the lit hero character and hero prop.
- Use distance haze/fog tinted to the ambient sky/room color so mid-ground and far elements recede naturally.
- Compose Pip's head and expressive eyes cleanly in the **upper-middle 30–62% vertical zone** so captions at **~23% from bottom** (`~77%` from top) never cover Pip's face, glasses, or expressive mouth.

---

## 5. Character & Caption Polish

- **Distinct Supporting Cast:** Every secondary character (e.g., elderly French woman, judge, lawyer) has a unique silhouette, hair sculpt, outfit color palette, and props — never clone a single generic dummy across scenes.
- **30 fps Living Motion:** Subtle breathing, blinking, arm gestures, prop interactions, and RMS-synced 3D mouth movement prevent static frozen frames.
- **Captions:** Bold uppercase **1–2 words** centered in the middle-lower safe zone (~23% from bottom, well clear of the bottom Shorts UI and right action buttons), crisp `#FFFFFF` fill with thick `#0B0A0C` outline, highlighting the currently spoken word in bright mustard-yellow **`#FFD43B`**.
- **Audio Pacing:** ~3.7–4.0 words/sec, pauses clamped `≤ 0.12s`, exact duration = trimmed voice + `0.25s` tail, sneaky storytelling bed ducked to `-20 dB` with a sharp `0.35s` drop before `"You see..."`, normalized to `-14 LUFS`.
