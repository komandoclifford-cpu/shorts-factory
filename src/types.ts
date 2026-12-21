export type PipExpression =
  | "neutral"
  | "curious"
  | "smug"
  | "shocked"
  | "panicked"
  | "laughing"
  | "confused"
  | "deadpan";

export type PipGesture =
  | "idle"
  | "point"
  | "wave"
  | "shrug"
  | "excited"
  | "walk";

export type LightMood = "day" | "golden" | "night";

export type WorldPreset = "street" | "room" | "plaza";

export interface WordTiming {
  word: string;
  start: number; // seconds
  end: number;   // seconds
}

export interface CameraKey {
  frame: number;
  /** Transition duration in frames (default: 23-frame eased glide) */
  duration?: number;
  /** Hard cut instead of glide (use sparingly) */
  cut?: boolean;
  pos: [number, number, number];
  look: [number, number, number];
  fov?: number;
  /** Camera roll in degrees (subtle 3-5 deg accents) */
  roll?: number;
  /** Continuous push-in speed multiplier during hold (default: 0.0022/frame) */
  pushRate?: number;
}

export interface ExpressionBeat {
  frame: number;
  expression: PipExpression;
  gesture?: PipGesture;
  /** Character X position in 3D world units */
  x?: number;
  /** Character Z position in 3D world units */
  z?: number;
  /** Body lean in degrees */
  lean?: number;
}

export interface ImpactKick {
  frame: number;
  /** Peak offset in world units (default 0.08) */
  strength?: number;
  /** Duration in frames (default 7) */
  duration?: number;
}

export interface SfxCue {
  time: number; // seconds
  type: "whoosh" | "pop" | "impact" | "riser";
  gainDb?: number;
}

export interface EpisodeConfig {
  episodeId: string;
  title: string;
  fps: number;
  durationInFrames: number;
  world: WorldPreset;
  mood: LightMood;
  /** Path relative to public/ for final mixed audio (e.g. "episodes/EP000_TEST/mix.wav") */
  audioSrc?: string;
  /** Subtle background depth-of-field blur strength (0 = off, 1 = subtle, 1.5 = strong CU) */
  dofStrength?: number;
  words: WordTiming[];
  /** Per-frame normalized speech loudness 0..1 (length = durationInFrames) */
  mouthEnvelope?: number[];
  cameraKeys: CameraKey[];
  expressionBeats: ExpressionBeat[];
  impactKicks?: ImpactKick[];
}
