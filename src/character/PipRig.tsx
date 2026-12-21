import React, { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import type { ExpressionBeat, LightMood, WordTiming } from "../types";
import { MOOD_PALETTES } from "../world/lighting";
import { drawPipToCanvas, PIP_CANVAS_H, PIP_CANVAS_W } from "./pipCanvas";

interface PipRigProps {
  frame: number;
  fps: number;
  mood: LightMood;
  beats: ExpressionBeat[];
  words: WordTiming[];
  mouthEnvelope?: number[];
}

/** Deterministic 4-frame blink curve (half -> shut -> shut -> half) every ~1.4-2.0s + on expression swaps */
function computeBlink(frame: number, swapFrames: number[]): number {
  for (const sf of swapFrames) {
    const dt = frame - sf;
    if (dt === 0 || dt === 3) return 0.5;
    if (dt === 1 || dt === 2) return 1.0;
  }
  // Natural irregular blink cadence (period 48-64 frames)
  const cycle = frame % 54;
  if (cycle === 32 || cycle === 35) return 0.5;
  if (cycle === 33 || cycle === 34) return 1.0;
  return 0;
}

/** Computes mouth openness (0..1) from per-frame RMS envelope or word timings */
function computeMouthOpen(
  frame: number,
  fps: number,
  words: WordTiming[],
  envelope?: number[]
): number {
  if (envelope && frame >= 0 && frame < envelope.length) {
    return Math.max(0, Math.min(1, envelope[frame]));
  }
  const t = frame / fps;
  for (const w of words) {
    if (t >= w.start && t <= w.end) {
      const dur = Math.max(0.08, w.end - w.start);
      const phase = (t - w.start) / dur;
      // Expressive syllable modulation inside each word
      const syllables = Math.max(1, Math.min(4, Math.ceil(w.word.length / 3.2)));
      const wave = 0.55 + 0.45 * Math.sin(phase * Math.PI * syllables * 2 - Math.PI * 0.5);
      const env = Math.sin(Math.min(1, phase) * Math.PI);
      return Math.max(0.18, Math.min(1, wave * (0.45 + 0.55 * env)));
    }
  }
  return 0;
}

export const PipRig: React.FC<PipRigProps> = ({
  frame,
  fps,
  mood,
  beats,
  words,
  mouthEnvelope,
}) => {
  const { camera } = useThree();
  const groupRef = useRef<THREE.Group>(null);

  // Offscreen HTML5 Canvas + Three.js CanvasTexture (re-drawn synchronously per frame)
  const { canvas, ctx, texture } = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = PIP_CANVAS_W;
    c.height = PIP_CANVAS_H;
    const context = c.getContext("2d")!;
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    return { canvas: c, ctx: context, texture: tex };
  }, []);

  useEffect(() => {
    return () => {
      texture.dispose();
    };
  }, [texture]);

  // Evaluate active expression beat (with 0-2 frame lead)
  const sortedBeats = useMemo(
    () => [...beats].sort((a, b) => a.frame - b.frame),
    [beats]
  );

  const swapFrames = useMemo(
    () => sortedBeats.slice(1).map((b) => b.frame),
    [sortedBeats]
  );

  let activeBeat: ExpressionBeat = sortedBeats[0] ?? {
    frame: 0,
    expression: "neutral",
    gesture: "idle",
    x: 0,
    z: 0,
    lean: 0,
  };
  let prevBeat = activeBeat;

  for (let i = 0; i < sortedBeats.length; i++) {
    if (sortedBeats[i].frame <= frame) {
      prevBeat = i > 0 ? sortedBeats[i - 1] : sortedBeats[i];
      activeBeat = sortedBeats[i];
    } else {
      break;
    }
  }

  // Smooth X/Z position interpolation across beats
  const moveT = Math.min(1, Math.max(0, (frame - activeBeat.frame) / 18));
  const smoothT = moveT * moveT * (3 - 2 * moveT);
  const posX = (prevBeat.x ?? 0) + ((activeBeat.x ?? 0) - (prevBeat.x ?? 0)) * smoothT;
  const posZ = (prevBeat.z ?? 0) + ((activeBeat.z ?? 0) - (prevBeat.z ?? 0)) * smoothT;

  const blink = computeBlink(frame, swapFrames);
  const mouthOpen = computeMouthOpen(frame, fps, words, mouthEnvelope);

  // Redraw Pip synchronously for deterministic frame-exact Remotion rendering
  drawPipToCanvas(ctx, {
    expression: activeBeat.expression,
    gesture: activeBeat.gesture ?? "idle",
    blink,
    mouthOpen,
    frame,
    leanDeg: activeBeat.lean ?? 0,
  });
  texture.needsUpdate = true;

  // Keep billboard facing camera horizontally (Y-axis only so Pip stays upright on the ground)
  const yaw = Math.atan2(camera.position.x - posX, camera.position.z - posZ);

  const palette = MOOD_PALETTES[mood];

  // World dimensions: Pip stands ~1.72m tall (soles at y = 0)
  const cardHeight = 2.05;
  const cardWidth = cardHeight * (PIP_CANVAS_W / PIP_CANVAS_H);
  // Canvas soles sit at y = 984/1040 -> offset card slightly so sneakers touch y = 0
  const cardCenterY = cardHeight * 0.5 - cardHeight * (56 / PIP_CANVAS_H);

  return (
    <group ref={groupRef} position={[posX, 0, posZ]}>
      {/* Grounded contact shadow blob directly beneath Pip's feet */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.012, 0]}>
        <circleGeometry args={[0.42, 24]} />
        <meshBasicMaterial
          color={palette.contactShadow}
          transparent
          opacity={0.44}
          depthWrite={false}
        />
      </mesh>

      {/* Pip 2D inked canvas billboard in 3D space (never receives world-ink rectangle) */}
      <mesh position={[0, cardCenterY, 0]} rotation={[0, yaw, 0]} renderOrder={5}>
        <planeGeometry args={[cardWidth, cardHeight]} />
        <meshBasicMaterial
          map={texture}
          color={palette.charTint}
          transparent
          alphaTest={0.04}
          side={THREE.DoubleSide}
        />
      </mesh>
    </group>
  );
};
