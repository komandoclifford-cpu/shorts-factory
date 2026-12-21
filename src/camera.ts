import type { CameraKey, ImpactKick } from "./types";

/** Measured standard camera glide length: 23 frames (~0.77s at 30fps) */
export const DEFAULT_GLIDE_FRAMES = 23;

/** Smooth cubic ease-in-out curve for cinematic 23-frame camera glides */
export function easeInOutCubic(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
}

export interface CameraState {
  pos: [number, number, number];
  look: [number, number, number];
  fov: number;
  rollDeg: number;
  /** Non-zero during the ~4 peak frames of an intentional whip-pan / zoom transition */
  transitionBlurPx: number;
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function lerpVec3(
  a: [number, number, number],
  b: [number, number, number],
  t: number
): [number, number, number] {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}

/**
 * Evaluates camera pose with:
 * - Smooth 23-frame easeInOutCubic glides (zero jarring 180-degree teleport flips)
 * - Subtle creeping push-in + gentle smooth handheld drift during holds
 * - Intentional fast whip-pan / zoom-through transitions when changing sets
 * - 7-frame alternating-sign impact kicks (e.g. heavy "REVOKED" stamp slam)
 */
export function evaluateCamera(
  frame: number,
  keys: CameraKey[],
  kicks: ImpactKick[] = []
): CameraState {
  if (keys.length === 0) {
    return { pos: [0, 1.45, 5.2], look: [0, 1.25, 0], fov: 40, rollDeg: 0, transitionBlurPx: 0 };
  }

  const sorted = [...keys].sort((a, b) => a.frame - b.frame);

  let idx = 0;
  for (let i = 0; i < sorted.length; i++) {
    if (sorted[i].frame <= frame) idx = i;
    else break;
  }

  const curr = sorted[idx];
  const prev = idx > 0 ? sorted[idx - 1] : curr;
  const trans = curr.cut ? "cut" : (curr.transition ?? "glide");
  const localFrame = Math.max(0, frame - curr.frame);

  let pos: [number, number, number] = [...curr.pos];
  let look: [number, number, number] = [...curr.look];
  let fov = curr.fov ?? 40;
  let rollDeg = curr.roll ?? 0;
  let transitionBlurPx = 0;

  if (idx > 0 && trans === "glide") {
    const glideDur = curr.duration ?? DEFAULT_GLIDE_FRAMES;
    if (glideDur > 0 && localFrame < glideDur) {
      const t = easeInOutCubic(localFrame / glideDur);
      pos = lerpVec3(prev.pos, curr.pos, t);
      look = lerpVec3(prev.look, curr.look, t);
      fov = lerp(prev.fov ?? 40, curr.fov ?? 40, t);
      rollDeg = lerp(prev.roll ?? 0, curr.roll ?? 0, t);

      // Subtle 3D parallax arc (~10 deg orbital angle shift) during glides
      const arcDir = idx % 2 === 0 ? 1 : -1;
      const arcAngle = Math.sin(Math.PI * t) * (10 * Math.PI / 180) * arcDir;
      const ox = pos[0] - look[0];
      const oz = pos[2] - look[2];
      const cosA = Math.cos(arcAngle);
      const sinA = Math.sin(arcAngle);
      pos = [
        look[0] + ox * cosA - oz * sinA,
        pos[1] + Math.sin(Math.PI * t) * 0.08,
        look[2] + ox * sinA + oz * cosA,
      ];
    }
  } else if (idx > 0 && (trans === "whip_left" || trans === "whip_right" || trans === "zoom_in")) {
    // Intentional fast 7-frame whip-pan / zoom-in settle into the new location
    const settleDur = curr.duration ?? 7;
    if (localFrame < settleDur) {
      const t = easeInOutCubic(localFrame / settleDur);
      const rem = 1 - t;
      if (trans === "whip_left" || trans === "whip_right") {
        const dir = trans === "whip_left" ? 1 : -1;
        pos = [curr.pos[0] + dir * 2.2 * rem, curr.pos[1], curr.pos[2]];
        look = [curr.look[0] + dir * 1.4 * rem, curr.look[1], curr.look[2]];
        rollDeg = (curr.roll ?? 0) + dir * 2.6 * rem;
      } else {
        // Fast zoom-through landing into the new beat
        pos = [curr.pos[0], curr.pos[1], curr.pos[2] + 1.8 * rem];
        fov = (curr.fov ?? 40) + 8 * rem;
      }
      transitionBlurPx = rem > 0.35 ? Math.round(rem * 6) : 0;
    }
  }

  // Also check if NEXT key is an incoming whip-pan within 3 frames (whip-out blur ramp)
  const next = idx + 1 < sorted.length ? sorted[idx + 1] : null;
  if (next) {
    const nextTrans = next.cut ? "cut" : (next.transition ?? "glide");
    const framesUntil = next.frame - frame;
    if (
      (nextTrans === "whip_left" || nextTrans === "whip_right" || nextTrans === "zoom_in") &&
      framesUntil > 0 &&
      framesUntil <= 3
    ) {
      const ramp = (4 - framesUntil) / 4; // 0.25 -> 0.75
      if (nextTrans === "whip_left" || nextTrans === "whip_right") {
        const dir = nextTrans === "whip_left" ? -1 : 1;
        pos = [pos[0] + dir * 1.6 * ramp * ramp, pos[1], pos[2]];
        look = [look[0] + dir * 1.1 * ramp * ramp, look[1], look[2]];
      } else {
        pos = [pos[0], pos[1], pos[2] - 1.2 * ramp * ramp];
      }
      transitionBlurPx = Math.max(transitionBlurPx, Math.round(ramp * 5));
    }
  }

  // Smooth slow push-in + gentle handheld drift during holds (zero dead freezes)
  const settleEnd =
    idx > 0 && trans === "glide"
      ? (curr.duration ?? DEFAULT_GLIDE_FRAMES)
      : idx > 0 && trans !== "cut"
      ? (curr.duration ?? 7)
      : 0;
  const holdFrames = Math.max(0, localFrame - settleEnd);
  if (holdFrames > 0) {
    const pushRate = curr.pushRate ?? 0.0018;
    const dx = look[0] - pos[0];
    const dy = look[1] - pos[1];
    const dz = look[2] - pos[2];
    const factor = Math.min(0.11, holdFrames * pushRate);
    // Gentle organic handheld micro-drift (never jarring)
    const driftX = Math.sin(frame * 0.045) * 0.032;
    const driftY = Math.cos(frame * 0.038) * 0.022;
    pos = [
      pos[0] + dx * factor + driftX,
      pos[1] + dy * factor + driftY,
      pos[2] + dz * factor,
    ];
  }

  // Apply 6-7 frame alternating-sign impact kicks (e.g. heavy stamp slam)
  for (const kick of kicks) {
    const dt = frame - kick.frame;
    const dur = kick.duration ?? 7;
    if (dt >= 0 && dt < dur) {
      const decay = 1 - dt / dur;
      const sign = dt % 2 === 0 ? 1 : -1;
      const amp = (kick.strength ?? 0.07) * decay * decay * sign;
      pos = [pos[0] + amp * 0.65, pos[1] + amp, pos[2]];
      rollDeg += sign * 0.5 * decay;
    }
  }

  return { pos, look, fov, rollDeg, transitionBlurPx };
}
