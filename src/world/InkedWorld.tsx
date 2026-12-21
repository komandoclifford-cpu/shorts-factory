import React, { useEffect, useMemo } from "react";
import * as THREE from "three";
import type { LightMood, WorldPreset } from "../types";
import { InkedBox, InkedCylinder, InkedSphere } from "./InkedProps";
import { createStylizedMaterial, MOOD_PALETTES } from "./lighting";

interface InkedWorldProps {
  preset: WorldPreset;
  mood: LightMood;
  frame: number;
}

/** Gradient sky dome matched to measured day/golden/night stops */
const SkyDome: React.FC<{ mood: LightMood }> = ({ mood }) => {
  const palette = MOOD_PALETTES[mood];
  const mat = useMemo(() => {
    return new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        uTop: { value: new THREE.Color(palette.skyTop) },
        uMid: { value: new THREE.Color(palette.skyMid) },
        uHor: { value: new THREE.Color(palette.skyHorizon) },
      },
      vertexShader: `
        varying vec3 vWorldPos;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: `
        uniform vec3 uTop;
        uniform vec3 uMid;
        uniform vec3 uHor;
        varying vec3 vWorldPos;
        void main() {
          float h = clamp(normalize(vWorldPos).y, 0.0, 1.0);
          vec3 col = mix(uHor, uMid, smoothstep(0.0, 0.22, h));
          col = mix(col, uTop, smoothstep(0.18, 0.65, h));
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });
  }, [palette.skyTop, palette.skyMid, palette.skyHorizon]);

  useEffect(() => () => mat.dispose(), [mat]);

  return (
    <mesh>
      <sphereGeometry args={[120, 24, 16]} />
      <primitive object={mat} attach="material" />
    </mesh>
  );
};

/** Stylized inked low-poly townhouse with roof, cornice, doorway, awning, and sky-lit windows */
const Townhouse: React.FC<{
  position: [number, number, number];
  rotationY?: number;
  width: number;
  height: number;
  depth: number;
  wallColor: string;
  roofColor: string;
  awningColor: string;
  mood: LightMood;
}> = ({
  position,
  rotationY = 0,
  width,
  height,
  depth,
  wallColor,
  roofColor,
  awningColor,
  mood,
}) => {
  const windowY1 = height * 0.52;
  const windowY2 = height * 0.78;
  const faceZ = depth * 0.5 + 0.04;

  return (
    <group position={position} rotation={[0, rotationY, 0]}>
      {/* Main building body */}
      <InkedBox
        args={[width, height, depth]}
        position={[0, height * 0.5, 0]}
        color={wallColor}
        mood={mood}
        inkThickness={0.055}
      />
      {/* Stone plinth base */}
      <InkedBox
        args={[width + 0.14, 0.55, depth + 0.14]}
        position={[0, 0.275, 0]}
        color="#B8B0A6"
        mood={mood}
        inkThickness={0.035}
      />
      {/* Upper cornice trim */}
      <InkedBox
        args={[width + 0.24, 0.32, depth + 0.24]}
        position={[0, height + 0.12, 0]}
        color="#EFE6D8"
        mood={mood}
        inkThickness={0.04}
      />
      {/* Pitched roof cap */}
      <InkedBox
        args={[width + 0.12, 1.05, depth + 0.12]}
        position={[0, height + 0.75, 0]}
        color={roofColor}
        mood={mood}
        inkThickness={0.05}
      />
      {/* Chimney */}
      <InkedBox
        args={[0.55, 1.2, 0.55]}
        position={[width * 0.28, height + 1.5, -depth * 0.15]}
        color="#A66556"
        mood={mood}
        inkThickness={0.035}
      />
      {/* Doorway */}
      <InkedBox
        args={[1.05, 1.85, 0.16]}
        position={[0, 1.0, faceZ]}
        color="#5B4A68"
        mood={mood}
        inkThickness={0.03}
      />
      {/* Striped shop awning */}
      <InkedBox
        args={[width * 0.76, 0.28, 0.85]}
        position={[0, 2.25, faceZ + 0.32]}
        rotation={[0.25, 0, 0]}
        color={awningColor}
        mood={mood}
        inkThickness={0.03}
      />
      {/* Second & third floor windows */}
      {[-width * 0.26, width * 0.26].map((wx, i) => (
        <React.Fragment key={i}>
          <InkedBox
            args={[0.88, 1.08, 0.14]}
            position={[wx, windowY1, faceZ]}
            color="#88C8F2"
            mood={mood}
            inkThickness={0.025}
            emissive={mood === "night" ? "#FFCC70" : "#5AA0D6"}
            emissiveIntensity={mood === "night" ? 0.65 : 0.15}
          />
          {height > 6.2 && (
            <InkedBox
              args={[0.88, 1.02, 0.14]}
              position={[wx, windowY2, faceZ]}
              color="#88C8F2"
              mood={mood}
              inkThickness={0.025}
              emissive={mood === "night" ? "#FFCC70" : "#5AA0D6"}
              emissiveIntensity={mood === "night" ? 0.5 : 0.15}
            />
          )}
        </React.Fragment>
      ))}
    </group>
  );
};

/** Stylized inked low-poly street tree */
const StylizedTree: React.FC<{
  position: [number, number, number];
  scale?: number;
  mood: LightMood;
}> = ({ position, scale = 1, mood }) => {
  return (
    <group position={position} scale={scale}>
      <InkedCylinder
        args={[0.16, 0.24, 1.9, 8]}
        position={[0, 0.95, 0]}
        color="#875D48"
        mood={mood}
        inkThickness={0.035}
      />
      <InkedSphere
        radius={1.08}
        detail={1}
        position={[0, 2.55, 0]}
        color="#56AD5E"
        mood={mood}
        inkThickness={0.055}
      />
      <InkedSphere
        radius={0.76}
        detail={1}
        position={[0.65, 2.25, 0.25]}
        color="#6CC468"
        mood={mood}
        inkThickness={0.045}
      />
      <InkedSphere
        radius={0.72}
        detail={1}
        position={[-0.58, 2.35, -0.2]}
        color="#479958"
        mood={mood}
        inkThickness={0.045}
      />
    </group>
  );
};

/** Stylized inked vintage lamppost */
const Lamppost: React.FC<{
  position: [number, number, number];
  mood: LightMood;
}> = ({ position, mood }) => {
  return (
    <group position={position}>
      <InkedCylinder
        args={[0.07, 0.14, 3.8, 8]}
        position={[0, 1.9, 0]}
        color="#393D56"
        mood={mood}
        inkThickness={0.022}
      />
      <InkedBox
        args={[0.38, 0.44, 0.38]}
        position={[0, 3.95, 0]}
        color="#FFF2BD"
        mood={mood}
        inkThickness={0.025}
        emissive="#FFD980"
        emissiveIntensity={mood === "day" ? 0.35 : 0.95}
      />
      <InkedBox
        args={[0.48, 0.12, 0.48]}
        position={[0, 4.22, 0]}
        color="#393D56"
        mood={mood}
        inkThickness={0.02}
      />
    </group>
  );
};

/** Fluffy stylized cloud slowly drifting across the sky */
const StylizedCloud: React.FC<{
  basePos: [number, number, number];
  speed: number;
  frame: number;
  scale?: number;
}> = ({ basePos, speed, frame, scale = 1 }) => {
  const x = basePos[0] + frame * speed;
  return (
    <group position={[x, basePos[1], basePos[2]]} scale={scale}>
      <mesh position={[0, 0, 0]}>
        <icosahedronGeometry args={[1.6, 1]} />
        <meshBasicMaterial color="#FCF9F2" />
      </mesh>
      <mesh position={[1.35, -0.22, 0.15]}>
        <icosahedronGeometry args={[1.2, 1]} />
        <meshBasicMaterial color="#EEF2FC" />
      </mesh>
      <mesh position={[-1.3, -0.25, -0.1]}>
        <icosahedronGeometry args={[1.15, 1]} />
        <meshBasicMaterial color="#E6ECF9" />
      </mesh>
    </group>
  );
};

/**
 * Reusable low-poly stylized 3D world system with crisp ink outlines,
 * warm directional key light + cool blue/purple shadows, atmospheric fog,
 * and preset scenes ("street", "room", "plaza").
 */
export const InkedWorld: React.FC<InkedWorldProps> = ({ preset, mood, frame }) => {
  const palette = MOOD_PALETTES[mood];

  const roadMat = useMemo(() => createStylizedMaterial("#8F94A8", mood), [mood]);
  const sidewalkMat = useMemo(() => createStylizedMaterial("#DED5C6", mood), [mood]);
  const grassMat = useMemo(() => createStylizedMaterial("#74BA66", mood), [mood]);

  return (
    <group>
      {/* Sky dome & distance horizon fog */}
      <SkyDome mood={mood} />
      <fog attach="fog" args={[palette.skyHorizon, palette.fogNear, palette.fogFar]} />

      {/* Warm directional key light + cool blue/purple hemisphere fill */}
      <hemisphereLight
        args={[palette.hemiSky, palette.hemiGround, palette.hemiIntensity]}
      />
      <directionalLight
        position={palette.sunPos}
        color={palette.sunColor}
        intensity={palette.sunIntensity}
        castShadow
        shadow-mapSize-width={512}
        shadow-mapSize-height={512}
        shadow-camera-near={1}
        shadow-camera-far={60}
        shadow-camera-left={-18}
        shadow-camera-right={18}
        shadow-camera-top={18}
        shadow-camera-bottom={-18}
        shadow-bias={-0.0004}
      />

      {preset === "room" ? (
        <group>
          {/* Cozy stylized inked studio/room preset */}
          <InkedBox args={[14, 0.3, 14]} position={[0, -0.15, 0]} color="#D6A876" mood={mood} inkThickness={0} />
          <InkedBox args={[14, 7.5, 0.4]} position={[0, 3.75, -5.2]} color="#EFE4D2" mood={mood} inkThickness={0.04} />
          <InkedBox args={[0.4, 7.5, 14]} position={[-6.8, 3.75, 0]} color="#DCE5F2" mood={mood} inkThickness={0.04} />
          <InkedBox args={[0.4, 7.5, 14]} position={[6.8, 3.75, 0]} color="#F5DEC8" mood={mood} inkThickness={0.04} />
          {/* Desk & glowing monitor */}
          <InkedBox args={[3.2, 0.18, 1.3]} position={[-2.1, 1.2, -3.4]} color="#B0794F" mood={mood} inkThickness={0.03} />
          <InkedBox args={[0.18, 1.2, 1.1]} position={[-3.5, 0.6, -3.4]} color="#4A4E69" mood={mood} inkThickness={0.025} />
          <InkedBox args={[0.18, 1.2, 1.1]} position={[-0.7, 0.6, -3.4]} color="#4A4E69" mood={mood} inkThickness={0.025} />
          <InkedBox args={[1.3, 0.82, 0.1]} position={[-2.1, 1.85, -3.6]} color="#8FD3FF" mood={mood} inkThickness={0.03} emissive="#6AC2FF" emissiveIntensity={0.45} />
          {/* Bookshelf */}
          <InkedBox args={[2.1, 3.2, 0.7]} position={[2.8, 1.6, -4.4]} color="#C88B59" mood={mood} inkThickness={0.04} />
          <InkedBox args={[1.7, 0.35, 0.5]} position={[2.8, 2.3, -4.25]} color="#E66A5C" mood={mood} inkThickness={0.02} />
          <InkedBox args={[1.7, 0.35, 0.5]} position={[2.8, 1.5, -4.25]} color="#53B8A8" mood={mood} inkThickness={0.02} />
          {/* Potted plant */}
          <InkedCylinder args={[0.35, 0.26, 0.55, 8]} position={[4.5, 0.28, -3.2]} color="#D66D50" mood={mood} inkThickness={0.025} />
          <InkedSphere radius={0.55} detail={1} position={[4.5, 0.98, -3.2]} color="#58B064" mood={mood} inkThickness={0.035} />
        </group>
      ) : (
        <group>
          {/* Colorful inked 3D street / plaza ground */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, -14]} receiveShadow material={grassMat}>
            <planeGeometry args={[120, 120]} />
          </mesh>

          {/* Main street roadway */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0, -14]} receiveShadow material={roadMat}>
            <planeGeometry args={[7.2, 76]} />
          </mesh>

          {/* Subtle inked crosswalk / road dashes (kept clear behind Pip at z=0) */}
          {[-4.5, -9, -13.5, -18, -22.5, -27, -31.5].map((z) => (
            <InkedBox
              key={z}
              args={[0.24, 0.02, 1.7]}
              position={[0, 0.01, z]}
              color="#F5EBD6"
              mood={mood}
              inkThickness={0.015}
              showEdges={false}
            />
          ))}

          {/* Left & Right raised inked sidewalks */}
          <InkedBox
            args={[4.2, 0.16, 76]}
            position={[-5.7, 0.06, -14]}
            color="#E4DAC9"
            mood={mood}
            inkThickness={0.03}
          />
          <InkedBox
            args={[4.2, 0.16, 76]}
            position={[5.7, 0.06, -14]}
            color="#E4DAC9"
            mood={mood}
            inkThickness={0.03}
          />

          {/* Left row of colorful inked townhouses */}
          <Townhouse
            position={[-6.8, 0.12, -4.8]}
            rotationY={Math.PI * 0.5}
            width={4.6}
            height={6.8}
            depth={4.2}
            wallColor="#F08A6C"
            roofColor="#596187"
            awningColor="#4DB6AC"
            mood={mood}
          />
          <Townhouse
            position={[-6.8, 0.12, -10.0]}
            rotationY={Math.PI * 0.5}
            width={4.8}
            height={8.2}
            depth={4.4}
            wallColor="#F4C768"
            roofColor="#A6535A"
            awningColor="#5C7AEA"
            mood={mood}
          />
          <Townhouse
            position={[-6.8, 0.12, -15.6]}
            rotationY={Math.PI * 0.5}
            width={5.0}
            height={7.4}
            depth={4.4}
            wallColor="#7BC8C2"
            roofColor="#4E587D"
            awningColor="#F27D65"
            mood={mood}
          />
          <Townhouse
            position={[-6.8, 0.12, -21.4]}
            rotationY={Math.PI * 0.5}
            width={5.0}
            height={9.0}
            depth={4.6}
            wallColor="#EFE2CD"
            roofColor="#B55D4C"
            awningColor="#E8A838"
            mood={mood}
          />

          {/* Right row of colorful inked townhouses */}
          <Townhouse
            position={[6.8, 0.12, -5.2]}
            rotationY={-Math.PI * 0.5}
            width={4.6}
            height={7.2}
            depth={4.2}
            wallColor="#78C2B8"
            roofColor="#B35B4C"
            awningColor="#F2B84B"
            mood={mood}
          />
          <Townhouse
            position={[6.8, 0.12, -10.6]}
            rotationY={-Math.PI * 0.5}
            width={4.8}
            height={6.4}
            depth={4.4}
            wallColor="#F4E3C9"
            roofColor="#58628A"
            awningColor="#E86F5C"
            mood={mood}
          />
          <Townhouse
            position={[6.8, 0.12, -16.2]}
            rotationY={-Math.PI * 0.5}
            width={5.0}
            height={8.6}
            depth={4.4}
            wallColor="#EC8C74"
            roofColor="#545B82"
            awningColor="#68B89E"
            mood={mood}
          />
          <Townhouse
            position={[6.8, 0.12, -22.0]}
            rotationY={-Math.PI * 0.5}
            width={5.0}
            height={7.8}
            depth={4.6}
            wallColor="#F5C469"
            roofColor="#9E5258"
            awningColor="#5E85DE"
            mood={mood}
          />

          {/* Distant European clock tower landmark with archway & glowing clockface */}
          <group position={[0, 0, -46]}>
            <InkedBox
              args={[5.6, 8.2, 4.4]}
              position={[0, 4.1, 0]}
              color="#E6C9B3"
              mood={mood}
              inkThickness={0.06}
            />
            {/* Archway entrance */}
            <InkedBox
              args={[2.2, 3.2, 0.35]}
              position={[0, 1.6, 2.15]}
              color="#4D5478"
              mood={mood}
              inkThickness={0.04}
            />
            {/* Mid cornice & upper belfry */}
            <InkedBox
              args={[6.1, 0.45, 4.9]}
              position={[0, 8.35, 0]}
              color="#F4EAE0"
              mood={mood}
              inkThickness={0.05}
            />
            <InkedBox
              args={[3.8, 5.2, 3.6]}
              position={[0, 11.1, 0]}
              color="#EFE0CF"
              mood={mood}
              inkThickness={0.06}
            />
            {/* Clock dial */}
            <InkedCylinder
              args={[1.15, 1.15, 0.25, 16]}
              position={[0, 11.4, 1.85]}
              rotation={[Math.PI * 0.5, 0, 0]}
              color="#FFF9EB"
              mood={mood}
              inkThickness={0.04}
            />
            {/* Clock hands */}
            <InkedBox
              args={[0.14, 0.72, 0.12]}
              position={[0, 11.65, 2.02]}
              color="#22202E"
              mood={mood}
              inkThickness={0.01}
              showEdges={false}
            />
            <InkedBox
              args={[0.55, 0.14, 0.12]}
              position={[0.24, 11.4, 2.02]}
              color="#22202E"
              mood={mood}
              inkThickness={0.01}
              showEdges={false}
            />
            {/* Spire roof */}
            <InkedCylinder
              args={[0.12, 2.9, 4.2, 4]}
              position={[0, 15.8, 0]}
              rotation={[0, Math.PI * 0.25, 0]}
              color="#556699"
              mood={mood}
              inkThickness={0.06}
            />
          </group>

          {/* Street trees, lampposts & inked street bollards */}
          <StylizedTree position={[-4.0, 0.12, -2.5]} scale={0.95} mood={mood} />
          <StylizedTree position={[4.1, 0.12, -7.8]} scale={1.08} mood={mood} />
          <StylizedTree position={[-4.0, 0.12, -13.2]} scale={1.02} mood={mood} />
          <StylizedTree position={[4.1, 0.12, -18.8]} scale={1.15} mood={mood} />

          <Lamppost position={[3.8, 0.12, -2.2]} mood={mood} />
          <Lamppost position={[-3.8, 0.12, -7.6]} mood={mood} />
          <Lamppost position={[3.8, 0.12, -13.0]} mood={mood} />
          <Lamppost position={[-3.8, 0.12, -18.5]} mood={mood} />

          {/* Street bollards lining curb */}
          {[-1.2, -4.4, -9.8, -15.2].map((z) => (
            <React.Fragment key={z}>
              <InkedCylinder args={[0.11, 0.13, 0.72, 8]} position={[-3.65, 0.48, z]} color="#484F70" mood={mood} inkThickness={0.02} />
              <InkedCylinder args={[0.11, 0.13, 0.72, 8]} position={[3.65, 0.48, z]} color="#484F70" mood={mood} inkThickness={0.02} />
            </React.Fragment>
          ))}

          {/* Fluffy drifting storybook clouds */}
          <StylizedCloud basePos={[-8, 17, -40]} speed={0.012} frame={frame} scale={1.6} />
          <StylizedCloud basePos={[7, 19, -46]} speed={0.009} frame={frame} scale={1.9} />
          <StylizedCloud basePos={[-1, 15.5, -52]} speed={0.015} frame={frame} scale={1.4} />
        </group>
      )}
    </group>
  );
};
