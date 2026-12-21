import React, { useLayoutEffect } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { evaluateCamera } from "./camera";
import { CaptionsOverlay } from "./captions/CaptionsOverlay";
import { PipRig } from "./character/PipRig";
import type { EpisodeConfig } from "./types";
import { InkedWorld } from "./world/InkedWorld";

const CameraRig: React.FC<{
  frame: number;
  config: EpisodeConfig;
}> = ({ frame, config }) => {
  const { camera } = useThree();
  const camState = evaluateCamera(frame, config.cameraKeys, config.impactKicks ?? []);

  // Apply camera pose synchronously so every Remotion still/frame is exact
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

export const ShortScene: React.FC<EpisodeConfig> = (config) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();

  const dofBlurPx = Math.max(0, (config.dofStrength ?? 1.0) * 2.4);

  return (
    <AbsoluteFill style={{ backgroundColor: "#7AAEE8" }}>
      {/* Main 3D inked world + Pip 2D rig */}
      <ThreeCanvas
        width={width}
        height={height}
        dpr={1}
        shadows
        camera={{ fov: 40, near: 0.1, far: 200, position: [0, 1.5, 5.4] }}
        gl={{
          antialias: true,
          powerPreference: "high-performance",
          toneMapping: THREE.ACESFilmicToneMapping,
          toneMappingExposure: 1.04,
        }}
      >
        <CameraRig frame={frame} config={config} />
        <InkedWorld preset={config.world} mood={config.mood} frame={frame} />
        <PipRig
          frame={frame}
          fps={fps}
          mood={config.mood}
          beats={config.expressionBeats}
          words={config.words}
          mouthEnvelope={config.mouthEnvelope}
        />
      </ThreeCanvas>

      {/* Lightweight atmospheric radial depth separation + cool cinema vignette */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          background:
            dofBlurPx > 0.1
              ? "radial-gradient(ellipse 46% 48% at 50% 54%, rgba(255,255,255,0) 48%, rgba(184, 208, 236, 0.14) 76%, rgba(28, 30, 58, 0.24) 100%)"
              : "radial-gradient(ellipse 75% 75% at 50% 50%, rgba(255,255,255,0) 62%, rgba(28, 30, 58, 0.22) 100%)",
          zIndex: 10,
        }}
      />

      {/* Word-level synced centered 1-to-2-word captions */}
      <CaptionsOverlay frame={frame} fps={fps} words={config.words} />

      {/* Mixed voice + SFX + ducked bed audio track */}
      {config.audioSrc ? <Audio src={staticFile(config.audioSrc)} /> : null}
    </AbsoluteFill>
  );
};
