import React, { useLayoutEffect, useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, Audio, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { evaluateCamera } from "./camera";
import { CaptionsOverlay } from "./captions/CaptionsOverlay";
import { PipRig } from "./character/PipRig";
import type {
  CameraKey,
  ExpressionBeat,
  LightMood,
  MoodBeat,
  PipExpression,
  PipGesture,
  PipProp,
  WordTiming,
} from "./types";
import { InkedBox, InkedCloud, InkedCylinder, InkedSign, InkedSphere } from "./world/InkedProps";
import { SkyDome } from "./world/InkedWorld";
import { createStylizedMaterial, evaluateMood, getBlendedPalette, syncLiveToneUniforms, type MoodPalette } from "./world/lighting";

export type JsonLocationPreset =
  | "street"
  | "office"
  | "courtroom"
  | "bank"
  | "airport"
  | "cafe"
  | "stage"
  | "nightDesk"
  | "mapGlobe";

export type JsonLighting = "warm" | "sunset" | "nightBlue";

export interface JsonBeat {
  beatText: string;
  startFrame?: number;
  endFrame?: number;
  locationPreset: JsonLocationPreset;
  lighting: JsonLighting;
  pipExpression: PipExpression;
  pipProp?: PipProp;
  gesture?: PipGesture;
  seated?: boolean;
  signTop?: string;
  badgePopup?: string;
  extraCharacter?: string;
  sfx?: string | string[];
}

export interface JsonEpisodeConfig {
  episodeId: string;
  title: string;
  description?: string;
  pinnedComment?: string;
  script?: string;
  fps?: number;
  durationInFrames: number;
  audioSrc?: string;
  words: WordTiming[];
  mouthEnvelope?: number[];
  beats: JsonBeat[];
  dpr?: number;
}

export const DEFAULT_JSON_EPISODE: JsonEpisodeConfig = {
  episodeId: "EP_TEMPLATE",
  title: "Reusable JSON Episode Template",
  fps: 30,
  durationInFrames: 150,
  words: [],
  beats: [
    {
      beatText: "Welcome to the reusable JSON episode runner.",
      startFrame: 0,
      endFrame: 150,
      locationPreset: "street",
      lighting: "warm",
      pipExpression: "smug",
      pipProp: "none",
      signTop: "SHORTS FACTORY",
      badgePopup: "READY",
    },
  ],
};

function mapLighting(lighting?: JsonLighting): LightMood {
  if (lighting === "sunset") return "golden";
  if (lighting === "nightBlue") return "night";
  return "day";
}

const ExtraCharacterCard: React.FC<{
  kind: string;
  position: [number, number, number];
  frame: number;
}> = ({ kind, position, frame }) => {
  const tex = useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 400;
    c.height = 640;
    const ctx = c.getContext("2d")!;
    const cx = 200;
    const k = kind.toLowerCase();
    const isExec = k.includes("exec") || k.includes("bank") || k.includes("boss") || k.includes("lawyer");
    const isJudge = k.includes("judge");

    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = "#16121C";
    ctx.lineWidth = 11;

    // Legs
    ctx.beginPath();
    ctx.moveTo(cx - 26, 420);
    ctx.lineTo(cx - 34, 608);
    ctx.moveTo(cx + 26, 420);
    ctx.lineTo(cx + 34, 608);
    ctx.stroke();

    // Torso
    ctx.fillStyle = isJudge ? "#242433" : isExec ? "#2D3D63" : "#354066";
    ctx.beginPath();
    ctx.roundRect(cx - 72, 245, 144, 185, 36);
    ctx.fill();
    ctx.stroke();

    if (isExec || isJudge) {
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.moveTo(cx - 24, 245);
      ctx.lineTo(cx, 322);
      ctx.lineTo(cx + 24, 245);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      if (isExec) {
        ctx.fillStyle = "#D93838";
        ctx.fillRect(cx - 8, 265, 16, 86);
      }
    }

    // Head
    ctx.fillStyle = isExec || isJudge ? "#F6D4B8" : "#2D3558";
    ctx.beginPath();
    ctx.arc(cx, 165, 72, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Eyes
    for (const d of [-1, 1]) {
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.ellipse(cx + d * 24, 158, 15, 19, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#16121C";
      ctx.beginPath();
      ctx.arc(cx + d * 24, 160, 5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Mouth
    ctx.strokeStyle = isExec || isJudge ? "#16121C" : "#FFFFFF";
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.moveTo(cx - 22, 200);
    ctx.quadraticCurveTo(cx, 188, cx + 22, 200);
    ctx.stroke();

    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.needsUpdate = true;
    return t;
  }, [kind]);

  const sway = Math.sin(frame * 0.08) * 0.025;
  return (
    <mesh position={[position[0] + sway, position[1], position[2]]}>
      <planeGeometry args={[1.35, 2.15]} />
      <meshBasicMaterial map={tex} transparent alphaTest={0.14} depthWrite={true} fog={false} side={THREE.DoubleSide} />
    </mesh>
  );
};

const JsonRoomWorld: React.FC<{
  preset: JsonLocationPreset;
  mood: LightMood;
  palette: MoodPalette;
  frame: number;
  sceneFrame: number;
  signTop?: string;
  badgePopup?: string;
  extraCharacter?: string;
}> = ({ preset, mood, palette, frame, sceneFrame, signTop, badgePopup, extraCharacter }) => {
  const tileFloor = useMemo(() => createStylizedMaterial("#EAE4DA", mood, { texture: "airport_tile", texRepeat: [8, 8] }), [mood]);
  const woodFloor = useMemo(() => createStylizedMaterial("#C9945E", mood, { texture: "wood", texRepeat: [6, 6] }), [mood]);
  const cobbleFloor = useMemo(() => createStylizedMaterial("#BEB9C8", mood, { texture: "cobblestone", texRepeat: [6, 8] }), [mood]);
  const carpetFloor = useMemo(() => createStylizedMaterial("#384B78", mood, { texture: "carpet", texRepeat: [6, 6] }), [mood]);

  const badgeScale = interpolate(sceneFrame, [8, 15, 19], [0.2, 1.08, 1.0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <group>
      <SkyDome palette={palette} />
      <fog attach="fog" args={[palette.skyHorizon, palette.fogNear, palette.fogFar]} />
      <hemisphereLight args={[palette.hemiSky, palette.hemiGround, palette.hemiIntensity]} />
      <directionalLight position={palette.sunPos} color={palette.sunColor} intensity={palette.sunIntensity} />

      {mood === "night" && (
        <pointLight position={[0.4, 3.8, 2.4]} color="#FFD27D" intensity={4.8} distance={14} decay={1.6} />
      )}

      {preset === "street" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]} material={cobbleFloor}>
            <planeGeometry args={[32, 32]} />
          </mesh>
          <InkedBox args={[4.4, 6.8, 3.6]} position={[-4.2, 3.4, -7.2]} color="#EE9374" mood={mood} texture="brick" inkThickness={0.05} />
          <InkedBox args={[4.6, 7.6, 3.6]} position={[4.2, 3.8, -7.6]} color="#F2C76E" mood={mood} texture="plaster" inkThickness={0.05} />
          <InkedBox args={[3.4, 5.2, 2.6]} position={[0.4, 2.6, -9.8]} color="#80C4BE" mood={mood} texture="plaster" inkThickness={0.045} />
          <InkedCloud position={[-3.2 + (frame % 400) * 0.004, 7.0, -18]} scale={1.1} mood={mood} />
          <InkedCloud position={[3.6, 7.6, -20]} scale={1.25} mood={mood} />
        </group>
      )}

      {preset === "office" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={carpetFloor}>
            <planeGeometry args={[24, 24]} />
          </mesh>
          <InkedBox args={[14, 7.6, 0.4]} position={[0, 3.8, -4.6]} color="#DCE2EE" mood={mood} texture="plaster" texRepeat={[4, 2]} inkThickness={0.04} />
          <InkedBox args={[4.6, 0.22, 1.6]} position={[0.3, 1.08, -2.0]} color="#8F5E3C" mood={mood} texture="wood" inkThickness={0.04} />
          <InkedBox args={[0.9, 0.65, 0.12]} position={[0.9, 1.52, -2.1]} color="#7AD0FF" mood={mood} emissive="#4FA8E8" emissiveIntensity={0.4} inkThickness={0.03} />
          <InkedBox args={[3.4, 2.2, 0.16]} position={[0, 3.6, -4.3]} color="#FFFFFF" mood={mood} inkThickness={0.045} />
        </group>
      )}

      {preset === "courtroom" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={woodFloor}>
            <planeGeometry args={[24, 24]} />
          </mesh>
          <InkedBox args={[14, 7.8, 0.4]} position={[0, 3.9, -4.8]} color="#7C5135" mood={mood} texture="wood" texRepeat={[5, 3]} inkThickness={0.04} />
          {/* Raised judge bench */}
          <InkedBox args={[4.8, 1.65, 1.5]} position={[0.2, 0.82, -2.4]} color="#623E28" mood={mood} texture="wood" inkThickness={0.05} />
          <InkedBox args={[5.1, 0.16, 1.7]} position={[0.2, 1.68, -2.4]} color="#D9B88E" mood={mood} texture="plaster" inkThickness={0.03} />
          <InkedCylinder args={[0.14, 0.14, 0.42, 8]} position={[1.1, 1.92, -2.2]} rotation={[0, 0, Math.PI * 0.5]} color="#4A2E1E" mood={mood} inkThickness={0.025} />
        </group>
      )}

      {preset === "bank" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={tileFloor}>
            <planeGeometry args={[26, 26]} />
          </mesh>
          <InkedBox args={[14, 7.8, 0.4]} position={[0, 3.9, -4.8]} color="#E8E1D3" mood={mood} texture="plaster" inkThickness={0.04} />
          {/* Marble columns */}
          <InkedCylinder args={[0.42, 0.46, 6.8, 12]} position={[-2.6, 3.4, -3.6]} color="#F4EFE6" mood={mood} texture="plaster" inkThickness={0.04} />
          <InkedCylinder args={[0.42, 0.46, 6.8, 12]} position={[2.6, 3.4, -3.6]} color="#F4EFE6" mood={mood} texture="plaster" inkThickness={0.04} />
          {/* Vault wheel accent */}
          <InkedCylinder args={[1.35, 1.35, 0.3, 18]} position={[0.45, 2.35, -4.45]} rotation={[Math.PI * 0.5, 0, 0]} color="#9BA5B8" mood={mood} texture="brushed_metal" inkThickness={0.05} />
          <InkedBox args={[4.4, 1.15, 1.2]} position={[0.2, 0.58, -1.7]} color="#536858" mood={mood} texture="wood" inkThickness={0.04} />
        </group>
      )}

      {preset === "airport" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]} material={tileFloor}>
            <planeGeometry args={[32, 32]} />
          </mesh>
          <InkedBox args={[36, 0.1, 14]} position={[0, -0.05, -13]} color="#6E748C" mood={mood} inkThickness={0} texture="plaster" />
          <InkedBox args={[0.55, 6.8, 0.6]} position={[-3.4, 3.4, -5.0]} color="#D8DDE8" mood={mood} texture="brushed_metal" inkThickness={0.04} />
          <InkedBox args={[0.55, 6.8, 0.6]} position={[3.4, 3.4, -5.0]} color="#D8DDE8" mood={mood} texture="brushed_metal" inkThickness={0.04} />
          <InkedBox args={[14, 1.1, 0.7]} position={[0, 6.0, -5.0]} color="#334570" mood={mood} texture="brushed_metal" inkThickness={0.04} />
          <InkedCloud position={[-3.2 + (frame % 350) * 0.004, 6.8, -18]} scale={1.15} mood={mood} />
        </group>
      )}

      {preset === "cafe" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -4]} material={cobbleFloor}>
            <planeGeometry args={[28, 28]} />
          </mesh>
          <InkedBox args={[8.5, 6.4, 0.4]} position={[0, 3.2, -5.4]} color="#F2D7B6" mood={mood} texture="plaster" inkThickness={0.04} />
          <InkedBox args={[6.4, 0.45, 1.4]} position={[0, 3.1, -4.6]} rotation={[0.25, 0, 0]} color="#D9483B" mood={mood} texture="plaster" inkThickness={0.035} />
          <InkedCylinder args={[0.78, 0.78, 0.12, 14]} position={[0.78, 1.02, -0.95]} color="#B87E4E" mood={mood} texture="wood" inkThickness={0.03} />
          <InkedCylinder args={[0.1, 0.14, 1.02, 8]} position={[0.78, 0.51, -0.95]} color="#393D56" mood={mood} inkThickness={0.02} />
        </group>
      )}

      {preset === "stage" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={woodFloor}>
            <planeGeometry args={[24, 24]} />
          </mesh>
          <InkedBox args={[14, 7.8, 0.4]} position={[0, 3.9, -4.8]} color="#2A335C" mood={mood} texture="carpet" inkThickness={0.04} />
          <InkedBox args={[1.4, 7.8, 0.7]} position={[-3.1, 3.9, -4.2]} color="#C93338" mood={mood} texture="carpet" inkThickness={0.04} />
          <InkedBox args={[1.4, 7.8, 0.7]} position={[3.1, 3.9, -4.2]} color="#C93338" mood={mood} texture="carpet" inkThickness={0.04} />
          <InkedBox args={[12, 1.1, 0.9]} position={[0, 6.2, -4.1]} color="#D93B3F" mood={mood} texture="carpet" inkThickness={0.04} />
        </group>
      )}

      {preset === "nightDesk" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={woodFloor}>
            <planeGeometry args={[22, 22]} />
          </mesh>
          <InkedBox args={[14, 7.6, 0.4]} position={[0, 3.8, -4.4]} color="#263564" mood={mood} texture="plaster" inkThickness={0.04} />
          {/* Corkboard */}
          <InkedBox args={[4.4, 3.0, 0.16]} position={[0.1, 3.1, -3.9]} color="#7D5234" mood={mood} texture="wood" inkThickness={0.05} />
          <InkedBox args={[4.05, 2.65, 0.18]} position={[0.1, 3.1, -3.86]} color="#D9A874" mood={mood} texture="corkboard" texRepeat={[3, 2]} inkThickness={0.03} />
          {/* Foreground desk + warm lamp */}
          <InkedBox args={[4.2, 0.22, 1.5]} position={[0.3, 1.05, -1.8]} color="#6E472D" mood={mood} texture="wood" inkThickness={0.04} />
          <InkedCylinder args={[0.18, 0.36, 0.28, 10]} position={[1.35, 1.48, -1.75]} color="#D4A038" mood={mood} inkThickness={0.025} />
        </group>
      )}

      {preset === "mapGlobe" && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -2]} material={tileFloor}>
            <planeGeometry args={[28, 28]} />
          </mesh>
          <group position={[0.38, 2.25, -2.1]} rotation={[0.2, frame * 0.025, 0.08]}>
            <InkedSphere radius={1.15} uvSphere color="#FFFFFF" mood={mood} texture="globe_map" texRepeat={[1, 1]} inkThickness={0.055} />
          </group>
          <InkedCylinder args={[0.14, 0.4, 0.85, 10]} position={[0.38, 0.42, -2.1]} color="#D4A038" mood={mood} texture="brushed_metal" inkThickness={0.03} />
        </group>
      )}

      {/* Optional custom top sign */}
      {signTop && (
        <InkedSign
          text={signTop}
          bg={mood === "night" ? "#16244F" : "#1E2B4D"}
          fg="#FFD43B"
          border="#16121C"
          size={[2.95, 0.72]}
          position={[0, 4.45, -3.55]}
        />
      )}

      {/* Optional pop-up badge */}
      {badgePopup && (
        <InkedSign
          text={badgePopup}
          bg="#E03131"
          fg="#FFD43B"
          border="#16121C"
          size={[2.35, 0.96]}
          position={[0.45, 2.95, -1.85]}
          rotation={[0, 0, -0.05]}
          scale={badgeScale}
        />
      )}

      {/* Optional secondary character */}
      {extraCharacter && (
        <ExtraCharacterCard
          kind={extraCharacter}
          position={preset === "cafe" ? [0.85, 1.08, -1.75] : [0.88, 1.08, -0.55]}
          frame={frame}
        />
      )}
    </group>
  );
};

const JsonCameraRig: React.FC<{
  frame: number;
  keys: CameraKey[];
}> = ({ frame, keys }) => {
  const { camera } = useThree();
  const camState = evaluateCamera(frame, keys);

  camera.position.set(camState.pos[0], camState.pos[1], camState.pos[2]);
  camera.up.set(0, 1, 0);
  camera.lookAt(camState.look[0], camState.look[1], camState.look[2]);
  if (Math.abs(camState.rollDeg) > 0.001) {
    camera.rotateZ((camState.rollDeg * Math.PI) / 180);
  }
  if (camera instanceof THREE.PerspectiveCamera && Math.abs(camera.fov - camState.fov) > 0.01) {
    camera.fov = camState.fov;
    camera.updateProjectionMatrix();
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
 * Reusable zero-code JSON Episode Composition (`JsonEpisode`):
 * Renders any `episodes/EP###/episode.json` defining an array of `beats` with
 * built-in 3D location presets, lighting moods, Pip expressions/props, custom
 * signs/badges, secondary characters, parallax camera glides, and safe captions.
 */
export const JsonEpisode: React.FC<JsonEpisodeConfig> = (config) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();

  const resolvedBeats = useMemo(() => {
    const beats = config.beats?.length ? config.beats : DEFAULT_JSON_EPISODE.beats;
    const total = Math.max(30, config.durationInFrames || 150);
    const step = total / beats.length;
    return beats.map((b, i) => ({
      ...b,
      startFrame: b.startFrame ?? Math.round(i * step),
      endFrame: b.endFrame ?? Math.round((i + 1) * step),
    }));
  }, [config.beats, config.durationInFrames]);

  const activeBeatIdx = useMemo(() => {
    let idx = 0;
    for (let i = 0; i < resolvedBeats.length; i++) {
      if (resolvedBeats[i].startFrame <= frame) idx = i;
      else break;
    }
    return idx;
  }, [resolvedBeats, frame]);

  const activeBeat = resolvedBeats[activeBeatIdx];
  const sceneFrame = Math.max(0, frame - activeBeat.startFrame);

  const moodBeats: MoodBeat[] = useMemo(
    () =>
      resolvedBeats.map((b, i) => ({
        frame: b.startFrame,
        mood: mapLighting(b.lighting),
        transitionFrames: i === 0 ? 1 : 22,
      })),
    [resolvedBeats]
  );

  const { mood, prevMood, blend } = evaluateMood(frame, mapLighting(resolvedBeats[0]?.lighting), moodBeats);
  const palette = useMemo(() => getBlendedPalette(prevMood, mood, blend), [prevMood, mood, blend]);
  syncLiveToneUniforms(palette);

  const cameraKeys: CameraKey[] = useMemo(() => {
    const keys: CameraKey[] = [];
    resolvedBeats.forEach((b, i) => {
      const len = Math.max(24, b.endFrame - b.startFrame);
      keys.push({
        frame: b.startFrame,
        transition: i === 0 ? "cut" : i % 2 === 0 ? "whip_right" : "whip_left",
        duration: 7,
        pos: [i % 2 === 0 ? 0.12 : -0.12, 1.88, 6.45],
        look: [0.0, 1.72, -1.35],
        fov: 46,
        roll: 0,
        pushRate: 0.0018,
      });
      if (len >= 52) {
        keys.push({
          frame: b.startFrame + Math.round(len * 0.45),
          transition: "glide",
          duration: 23,
          pos: [i % 2 === 0 ? -0.18 : 0.18, 1.8, 5.55],
          look: [0.04, 1.78, -1.25],
          fov: 44,
          roll: i % 2 === 0 ? -1.2 : 1.2,
          pushRate: 0.002,
        });
      }
    });
    return keys;
  }, [resolvedBeats]);

  const expressionBeats: ExpressionBeat[] = useMemo(
    () =>
      resolvedBeats.map((b) => ({
        frame: b.startFrame,
        expression: b.pipExpression ?? "neutral",
        gesture: b.gesture ?? "idle",
        prop: b.pipProp ?? "none",
        seated: b.seated ?? false,
        snap: true,
        x: b.extraCharacter ? -0.58 : -0.35,
        y: b.seated ? 0.42 : 0,
        z: 0.3,
        scale: 0.96,
      })),
    [resolvedBeats]
  );

  const camState = evaluateCamera(frame, cameraKeys);

  return (
    <AbsoluteFill style={{ backgroundColor: palette.skyMid }}>
      <div
        style={{
          width: "100%",
          height: "100%",
          filter: camState.transitionBlurPx > 0 ? `blur(${camState.transitionBlurPx}px)` : undefined,
          transform: camState.transitionBlurPx > 0 ? "scale(1.03)" : undefined,
        }}
      >
        <ThreeCanvas
          width={width}
          height={height}
          dpr={config.dpr ?? 0.5}
          camera={{ fov: 46, near: 0.1, far: 200, position: [0, 1.88, 6.45] }}
          gl={{
            antialias: false,
            powerPreference: "high-performance",
            toneMapping: THREE.ACESFilmicToneMapping,
            toneMappingExposure: 1.06,
          }}
        >
          <JsonCameraRig frame={frame} keys={cameraKeys} />
          <JsonRoomWorld
            preset={activeBeat.locationPreset}
            mood={mood}
            palette={palette}
            frame={frame}
            sceneFrame={sceneFrame}
            signTop={activeBeat.signTop}
            badgePopup={activeBeat.badgePopup}
            extraCharacter={activeBeat.extraCharacter}
          />
          <PipRig
            frame={frame}
            fps={fps}
            mood={mood}
            beats={expressionBeats}
            words={config.words}
            mouthEnvelope={config.mouthEnvelope}
          />
        </ThreeCanvas>
      </div>

      <CaptionsOverlay frame={frame} fps={fps} words={config.words} />
      {config.audioSrc ? <Audio src={staticFile(config.audioSrc)} /> : null}
    </AbsoluteFill>
  );
};
