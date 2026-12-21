import React, { useEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import type { ExpressionBeat, LightMood, WordTiming } from "../types";
import { MOOD_PALETTES } from "../world/lighting";
import { getContactShadowTexture } from "../world/textures";
import { drawPipToCanvas, PIP_CANVAS_H, PIP_CANVAS_W } from "./pipCanvas";

interface PipRigProps {
  frame: number;
  fps: number;
  mood: LightMood;
  beats: ExpressionBeat[];
  words: WordTiming[];
  mouthEnvelope?: number[];
}

function computeBlink(frame: number, swapFrames: number[]): number {
  for (const sf of swapFrames) {
    const dt = frame - sf;
    if (dt === 0 || dt === 3) return 0.5;
    if (dt === 1 || dt === 2) return 1.0;
  }
  const cycle = frame % 54;
  if (cycle === 32 || cycle === 35) return 0.5;
  if (cycle === 33 || cycle === 34) return 1.0;
  return 0;
}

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
      const syllables = Math.max(1, Math.min(4, Math.ceil(w.word.length / 3.2)));
      const wave = 0.55 + 0.45 * Math.sin(phase * Math.PI * syllables * 2 - Math.PI * 0.5);
      const env = Math.sin(Math.min(1, phase) * Math.PI);
      return Math.max(0.18, Math.min(1, wave * (0.45 + 0.55 * env)));
    }
  }
  return 0;
}

/**
 * Pip 2D-in-3D Billboard Rig (Bug #2 Fixed):
 * - Crisp cutout transparency (transparent: true, alphaTest: 0.12, depthWrite: true, fog: false)
 * - ZERO offset shadow rectangle behind Pip's torso/shoulder
 * - Grounded soft feathered directional floor contact shadow only
 */
export const PipRig: React.FC<PipRigProps> = ({
  frame,
  fps,
  mood,
  beats,
  words,
  mouthEnvelope,
}) => {
  const { camera } = useThree();

  const { ctx, texture } = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = PIP_CANVAS_W;
    c.height = PIP_CANVAS_H;
    const context = c.getContext("2d")!;
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    return { ctx: context, texture: tex };
  }, []);

  useEffect(() => () => texture.dispose(), [texture]);

  const shadowTex = useMemo(() => getContactShadowTexture(), []);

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
    y: 0,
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

  // Snap position cleanly if beat requests snap (e.g., on scene whip-pan), else smooth ease
  const moveT = activeBeat.snap
    ? 1
    : Math.min(1, Math.max(0, (frame - activeBeat.frame) / 16));
  const smoothT = moveT * moveT * (3 - 2 * moveT);

  const posX = (prevBeat.x ?? 0) + ((activeBeat.x ?? 0) - (prevBeat.x ?? 0)) * smoothT;
  const posY = (prevBeat.y ?? 0) + ((activeBeat.y ?? 0) - (prevBeat.y ?? 0)) * smoothT;
  const posZ = (prevBeat.z ?? 0) + ((activeBeat.z ?? 0) - (prevBeat.z ?? 0)) * smoothT;
  const scale = activeBeat.scale ?? 1.0;

  const blink = computeBlink(frame, swapFrames);
  const mouthOpen = computeMouthOpen(frame, fps, words, mouthEnvelope);

  drawPipToCanvas(ctx, {
    expression: activeBeat.expression,
    gesture: activeBeat.gesture ?? "idle",
    prop: activeBeat.prop ?? "none",
    seated: activeBeat.seated ?? false,
    blink,
    mouthOpen,
    frame,
    leanDeg: activeBeat.lean ?? 0,
  });
  texture.needsUpdate = true;

  const yaw = Math.atan2(camera.position.x - posX, camera.position.z - posZ);
  const palette = MOOD_PALETTES[mood];

  const cardHeight = 2.08 * scale;
  const cardWidth = cardHeight * (PIP_CANVAS_W / PIP_CANVAS_H);
  const cardCenterY = cardHeight * 0.5 - cardHeight * (56 / PIP_CANVAS_H);

  return (
    <group position={[posX, posY, posZ]}>
      {/* Soft feathered directional floor contact shadow ONLY (never behind body) */}
      {!activeBeat.seated && (
        <mesh
          rotation={[-Math.PI / 2, 0, 0]}
          position={[-0.08, 0.014, -0.04]}
          scale={[1.15 * scale, 0.82 * scale, 1]}
        >
          <planeGeometry args={[1.05, 1.05]} />
          <meshBasicMaterial
            map={shadowTex}
            transparent
            opacity={0.78}
            depthWrite={false}
            fog={false}
          />
        </mesh>
      )}

      {/* Pip 2D crisp alpha-cutout billboard (zero rectangular artifact, zero fog washout) */}
      <mesh position={[0, cardCenterY, 0]} rotation={[0, yaw, 0]}>
        <planeGeometry args={[cardWidth, cardHeight]} />
        <meshBasicMaterial
          map={texture}
          color={palette.charTint}
          transparent
          alphaTest={0.14}
          depthWrite={true}
          fog={false}
          side={THREE.DoubleSide}
        />
      </mesh>
    </group>
  );
};
