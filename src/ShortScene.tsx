import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { evaluateCamera } from "./camera";
import { CaptionsOverlay } from "./captions/CaptionsOverlay";
import { PipRig } from "./character/PipRig";
import type { EpisodeConfig } from "./types";
import { Ep001AirlineWorld } from "./world/Ep001AirlineWorld";
import { InkedWorld } from "./world/InkedWorld";
import { evaluateMood, getBlendedPalette, syncLiveToneUniforms } from "./world/lighting";

const CameraRig: React.FC<{
  frame: number;
  config: EpisodeConfig;
}> = ({ frame, config }) => {
  const { camera } = useThree();
  const camState = evaluateCamera(frame, config.cameraKeys, config.impactKicks ?? []);

  camera.position.set(camState.pos[0], camState.pos[1], camState.pos[2]);
  camera.up.set(0, 1, 0);
  camera.lookAt(camState.look[0], camState.look[1], camState.look[2]);
  if (Math.abs(camState.rollDeg) > 0.001) {
    camera.rotateZ((camState.rollDeg * Math.PI) / 180);
  }
  if (camera instanceof THREE.PerspectiveCamera) {
    if (Math.abs(camera.fov - camState.fov) > 0.01) {
      camera.fov = camState.fov;
      camera.updateProjectionMatrix();
    }
  }
  camera.updateMatrixWorld();

  useLayoutEffect(() => {
    if (camera instanceof THREE.PerspectiveCamera) {
      camera.fov = camState.fov;
      camera.updateProjectionMatrix();
    }
  }, [camera, camState.fov]);

  return null;
};

/**
 * Main Remotion Short Composition (Upgrades #1-#6):
 * - ZERO muddy grey vignette/spotlight washout (clean, bright, high-contrast)
 * - Smooth per-beat story mood transitions (warm sunlit setup -> deep night-blue reveal)
 * - Crisp Pip 2D cutout rig (zero rectangular artifact)
 * - Procedural painted canvas textures on every 3D surface
 * - Smooth 23-frame easeInOutCubic camera glides & intentional whip-pan transitions
 * - YouTube Shorts safe-zone captions (28% from bottom, mustard-yellow active highlight)
 */
export const ShortScene: React.FC<EpisodeConfig> = (config) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();

  const { mood, prevMood, blend } = evaluateMood(frame, config.mood, config.moodBeats);
  const palette = useMemo(
    () => getBlendedPalette(prevMood, mood, blend),
    [prevMood, mood, blend]
  );
  syncLiveToneUniforms(palette);

  const camState = evaluateCamera(frame, config.cameraKeys, config.impactKicks ?? []);

  // Determine active scene beat for multi-set story episodes (e.g. EP001)
  const activeScene = useMemo(() => {
    const scenes = config.sceneBeats ?? [];
    if (scenes.length === 0) return "default";
    let curr = scenes[0].scene;
    for (const s of scenes) {
      if (s.frame <= frame) curr = s.scene;
      else break;
    }
    return curr;
  }, [config.sceneBeats, frame]);

  const activeSceneStart = useMemo(() => {
    const scenes = config.sceneBeats ?? [];
    let start = 0;
    for (const s of scenes) {
      if (s.frame <= frame) start = s.frame;
      else break;
    }
    return start;
  }, [config.sceneBeats, frame]);

  return (
    <AbsoluteFill style={{ backgroundColor: palette.skyMid }}>
      <div
        style={{
          width: "100%",
          height: "100%",
          filter:
            camState.transitionBlurPx > 0
              ? `blur(${camState.transitionBlurPx}px)`
              : undefined,
          transform: camState.transitionBlurPx > 0 ? "scale(1.03)" : undefined,
        }}
      >
        <ThreeCanvas
          width={width}
          height={height}
          dpr={1}
          camera={{ fov: 40, near: 0.1, far: 200, position: [0, 1.5, 5.4] }}
          gl={{
            antialias: false,
            powerPreference: "high-performance",
            toneMapping: THREE.ACESFilmicToneMapping,
            toneMappingExposure: 1.06,
          }}
        >
          <CameraRig frame={frame} config={config} />
          {config.world === "ep001_airline" ? (
            <Ep001AirlineWorld
              scene={activeScene}
              sceneFrame={Math.max(0, frame - activeSceneStart)}
              frame={frame}
              mood={mood}
              palette={palette}
            />
          ) : (
            <InkedWorld preset={config.world} mood={mood} palette={palette} frame={frame} />
          )}
          <PipRig
            frame={frame}
            fps={fps}
            mood={mood}
            beats={config.expressionBeats}
            words={config.words}
            mouthEnvelope={config.mouthEnvelope}
          />
        </ThreeCanvas>
      </div>

      {/* Safe-zone 1-2 word mustard-highlight captions */}
      <CaptionsOverlay frame={frame} fps={fps} words={config.words} />

      {/* Mixed voice + SFX + -20 dB ducked storytelling bed */}
      {config.audioSrc ? <Audio src={staticFile(config.audioSrc)} /> : null}
    </AbsoluteFill>
  );
};
