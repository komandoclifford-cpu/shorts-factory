import type { CameraKey, ImpactKick } from "./types";

/** Measured standard camera transition length: 23 frames (~0.77s at 30fps) */
export const DEFAULT_GLIDE_FRAMES = 23;

/** Ken Perlin symmetric smootherstep: zero 1st & 2nd derivatives at endpoints */
export function smootherstep(t: number): number {
  const x = Math.max(0, Math.min(1, t));
  return x * x * x * (x * (x * 6 - 15) + 10);
}

export interface CameraState {
  pos: [number, number, number];
  look: [number, number, number];
  fov: number;
  rollDeg: number;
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
 * Evaluates camera pose at a given frame using 23-frame smootherstep glides,
 * subtle creeping push-ins during holds (zero dead static frames), and optional
 * 7-frame alternating-sign impact kicks.
 */
export function evaluateCamera(
  frame: number,
  keys: CameraKey[],
  kicks: ImpactKick[] = []
): CameraState {
  if (keys.length === 0) {
    return { pos: [0, 1.45, 5.2], look: [0, 1.25, 0], fov: 40, rollDeg: 0 };
  }

  const sorted = [...keys].sort((a, b) => a.frame - b.frame);

  // Find active keyframe index (last key whose frame <= current frame)
  let idx = 0;
  for (let i = 0; i < sorted.length; i++) {
    if (sorted[i].frame <= frame) {
      idx = i;
    } else {
      break;
    }
  }

  const curr = sorted[idx];
  const prev = idx > 0 ? sorted[idx - 1] : curr;
  const glideDur = curr.cut ? 0 : (curr.duration ?? DEFAULT_GLIDE_FRAMES);
  const localFrame = Math.max(0, frame - curr.frame);

  let pos: [number, number, number];
  let look: [number, number, number];
  let fov: number;
  let rollDeg: number;

  if (idx > 0 && glideDur > 0 && localFrame < glideDur) {
    const t = smootherstep(localFrame / glideDur);
    pos = lerpVec3(prev.pos, curr.pos, t);
    look = lerpVec3(prev.look, curr.look, t);
    fov = lerp(prev.fov ?? 40, curr.fov ?? 40, t);
    rollDeg = lerp(prev.roll ?? 0, curr.roll ?? 0, t);
  } else {
    pos = [...curr.pos];
    look = [...curr.look];
    fov = curr.fov ?? 40;
    rollDeg = curr.roll ?? 0;

    // Continuous subtle push-in during holds (0.18-0.30%/f) to prevent static freezes
    const holdFrames = Math.max(0, localFrame - glideDur);
    const pushRate = curr.pushRate ?? 0.0022;
    if (holdFrames > 0 && pushRate !== 0) {
      const dx = look[0] - pos[0];
      const dy = look[1] - pos[1];
      const dz = look[2] - pos[2];
      // Clamp push so camera never clips into subject (max 14% of distance)
      const factor = Math.min(0.14, holdFrames * pushRate);
      pos = [pos[0] + dx * factor, pos[1] + dy * factor, pos[2] + dz * factor];
    }
  }

  // Apply 6-7 frame alternating-sign impact kicks (15 Hz at 30fps)
  for (const kick of kicks) {
    const dt = frame - kick.frame;
    const dur = kick.duration ?? 7;
    if (dt >= 0 && dt < dur) {
      const decay = 1 - dt / dur;
      const sign = dt % 2 === 0 ? 1 : -1;
      const amp = (kick.strength ?? 0.06) * decay * decay * sign;
      pos = [pos[0] + amp * 0.7, pos[1] + amp, pos[2]];
      rollDeg += sign * 0.35 * decay;
    }
  }

  return { pos, look, fov, rollDeg };
}
