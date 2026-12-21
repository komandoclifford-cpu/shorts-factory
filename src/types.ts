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

export type PipProp =
  | "none"
  | "golden_ticket"
  | "companion_pass"
  | "cash_stack"
  | "croissant"
  | "sandwich";

export type LightMood = "day" | "golden" | "night";

export type WorldPreset = "street" | "room" | "plaza" | "ep001_airline";

export type CameraTransition = "glide" | "whip_left" | "whip_right" | "zoom_in" | "cut";

export interface WordTiming {
  word: string;
  start: number; // seconds
  end: number;   // seconds
}

export interface CameraKey {
  frame: number;
  /** Transition duration in frames (default: 23-frame easeInOutCubic glide) */
  duration?: number;
  /** Transition style: smooth glide (default), intentional whip-pan, zoom-through, or cut */
  transition?: CameraTransition;
  /** Legacy alias for transition: "cut" */
  cut?: boolean;
  pos: [number, number, number];
  look: [number, number, number];
  fov?: number;
  /** Camera roll in degrees (subtle 1.5-4 deg accents) */
  roll?: number;
  /** Continuous push-in speed during holds (default: 0.0018/frame) */
  pushRate?: number;
}

export interface ExpressionBeat {
  frame: number;
  expression: PipExpression;
  gesture?: PipGesture;
  prop?: PipProp;
  seated?: boolean;
  /** Snap immediately to x/y/z on scene changes instead of sliding across sets */
  snap?: boolean;
  x?: number;
  y?: number;
  z?: number;
  scale?: number;
  lean?: number;
}

export interface MoodBeat {
  frame: number;
  mood: LightMood;
  /** Frames over which lighting smoothly transitions (default: 24) */
  transitionFrames?: number;
}

export interface SceneBeat {
  frame: number;
  scene: string;
  label?: string;
}

export interface ImpactKick {
  frame: number;
  strength?: number;
  duration?: number;
}

export interface SfxCue {
  time: number;
  type: "whoosh" | "pop" | "cash" | "chime" | "paper" | "stamp" | "impact" | "riser";
  gainDb?: number;
}

export interface EpisodeConfig {
  episodeId: string;
  title: string;
  fps: number;
  durationInFrames: number;
  world: WorldPreset;
  mood: LightMood;
  audioSrc?: string;
  words: WordTiming[];
  mouthEnvelope?: number[];
  cameraKeys: CameraKey[];
  expressionBeats: ExpressionBeat[];
  moodBeats?: MoodBeat[];
  sceneBeats?: SceneBeat[];
  impactKicks?: ImpactKick[];
  qaFrames?: number[];
}
