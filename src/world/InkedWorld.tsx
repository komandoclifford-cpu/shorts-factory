import React, { useEffect, useMemo } from "react";
import * as THREE from "three";
import type { LightMood, WorldPreset } from "../types";
import { InkedBox, InkedCloud, InkedCylinder, InkedSphere } from "./InkedProps";
import { createStylizedMaterial, MOOD_PALETTES, type MoodPalette } from "./lighting";

interface InkedWorldProps {
  preset: WorldPreset;
  mood: LightMood;
  palette?: MoodPalette;
  frame: number;
}

/** Gradient sky dome driven smoothly by live blended MoodPalette */
export const SkyDome: React.FC<{ palette: MoodPalette }> = ({ palette }) => {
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
  }, []);

  mat.uniforms.uTop.value.set(palette.skyTop);
  mat.uniforms.uMid.value.set(palette.skyMid);
  mat.uniforms.uHor.value.set(palette.skyHorizon);

  useEffect(() => () => mat.dispose(), [mat]);

  return (
    <mesh>
      <sphereGeometry args={[120, 24, 16]} />
      <primitive object={mat} attach="material" />
    </mesh>
  );
};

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
  brick?: boolean;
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
  brick = false,
}) => {
  const windowY1 = height * 0.52;
  const windowY2 = height * 0.78;
  const faceZ = depth * 0.5 + 0.04;

  return (
    <group position={position} rotation={[0, rotationY, 0]}>
      <InkedBox
        args={[width, height, depth]}
        position={[0, height * 0.5, 0]}
        color={wallColor}
        mood={mood}
        inkThickness={0.055}
        texture={brick ? "brick" : "plaster"}
        texRepeat={[2, 3]}
      />
      <InkedBox
        args={[width + 0.14, 0.55, depth + 0.14]}
        position={[0, 0.275, 0]}
        color="#BEB5A8"
        mood={mood}
        inkThickness={0.035}
        texture="plaster"
      />
      <InkedBox
        args={[width + 0.24, 0.32, depth + 0.24]}
        position={[0, height + 0.12, 0]}
        color="#F4ECE0"
        mood={mood}
        inkThickness={0.04}
        texture="plaster"
      />
      <InkedBox
        args={[width + 0.12, 1.05, depth + 0.12]}
        position={[0, height + 0.75, 0]}
        color={roofColor}
        mood={mood}
        inkThickness={0.05}
        texture="brick"
      />
      <InkedBox
        args={[1.05, 1.85, 0.16]}
        position={[0, 1.0, faceZ]}
        color="#6A4D3E"
        mood={mood}
        inkThickness={0.03}
        texture="wood"
      />
      <InkedBox
        args={[width * 0.76, 0.28, 0.85]}
        position={[0, 2.25, faceZ + 0.32]}
        rotation={[0.25, 0, 0]}
        color={awningColor}
        mood={mood}
        inkThickness={0.03}
        texture="plaster"
      />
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

const StylizedTree: React.FC<{
  position: [number, number, number];
  scale?: number;
  mood: LightMood;
}> = ({ position, scale = 1, mood }) => (
  <group position={position} scale={scale}>
    <InkedCylinder args={[0.16, 0.24, 1.9, 8]} position={[0, 0.95, 0]} color="#8A5E44" mood={mood} inkThickness={0.035} texture="wood" />
    <InkedSphere radius={1.08} detail={1} position={[0, 2.55, 0]} color="#56B55E" mood={mood} inkThickness={0.055} />
    <InkedSphere radius={0.76} detail={1} position={[0.65, 2.25, 0.25]} color="#6ECC68" mood={mood} inkThickness={0.045} />
    <InkedSphere radius={0.72} detail={1} position={[-0.58, 2.35, -0.2]} color="#479F58" mood={mood} inkThickness={0.045} />
  </group>
);

const Lamppost: React.FC<{ position: [number, number, number]; mood: LightMood }> = ({ position, mood }) => (
  <group position={position}>
    <InkedCylinder args={[0.07, 0.14, 3.8, 8]} position={[0, 1.9, 0]} color="#393D56" mood={mood} inkThickness={0.022} texture="brushed_metal" />
    <InkedBox args={[0.38, 0.44, 0.38]} position={[0, 3.95, 0]} color="#FFF2BD" mood={mood} inkThickness={0.025} emissive="#FFD980" emissiveIntensity={mood === "day" ? 0.35 : 0.95} />
    <InkedBox args={[0.48, 0.12, 0.48]} position={[0, 4.22, 0]} color="#393D56" mood={mood} inkThickness={0.02} />
  </group>
);

export const InkedWorld: React.FC<InkedWorldProps> = ({ preset, mood, palette: palProp, frame }) => {
  const palette = palProp ?? MOOD_PALETTES[mood];

  const roadMat = useMemo(() => createStylizedMaterial("#9EA4B8", mood, { texture: "cobblestone", texRepeat: [3, 24] }), [mood]);
  const grassMat = useMemo(() => createStylizedMaterial("#74BA66", mood, { texture: "plaster", texRepeat: [12, 12] }), [mood]);

  return (
    <group>
      <SkyDome palette={palette} />
      <fog attach="fog" args={[palette.skyHorizon, palette.fogNear, palette.fogFar]} />

      <hemisphereLight args={[palette.hemiSky, palette.hemiGround, palette.hemiIntensity]} />
      <directionalLight position={palette.sunPos} color={palette.sunColor} intensity={palette.sunIntensity} />

      {preset === "room" ? (
        <group>
          <InkedBox args={[14, 0.3, 14]} position={[0, -0.15, 0]} color="#CFA06E" mood={mood} inkThickness={0} texture="wood" texRepeat={[4, 4]} />
          <InkedBox args={[14, 7.5, 0.4]} position={[0, 3.75, -5.2]} color="#EFE4D2" mood={mood} inkThickness={0.04} texture="plaster" texRepeat={[4, 2]} />
          <InkedBox args={[0.4, 7.5, 14]} position={[-6.8, 3.75, 0]} color="#DCE5F2" mood={mood} inkThickness={0.04} texture="plaster" />
          <InkedBox args={[0.4, 7.5, 14]} position={[6.8, 3.75, 0]} color="#F5DEC8" mood={mood} inkThickness={0.04} texture="plaster" />
          <InkedBox args={[3.2, 0.18, 1.3]} position={[-2.1, 1.2, -3.4]} color="#B0794F" mood={mood} inkThickness={0.03} texture="wood" />
          <InkedBox args={[2.1, 3.2, 0.7]} position={[2.8, 1.6, -4.4]} color="#C88B59" mood={mood} inkThickness={0.04} texture="wood" />
        </group>
      ) : (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, -14]} material={grassMat}>
            <planeGeometry args={[120, 120]} />
          </mesh>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0, -14]} material={roadMat}>
            <planeGeometry args={[7.2, 76]} />
          </mesh>

          <InkedBox args={[4.2, 0.16, 76]} position={[-5.7, 0.06, -14]} color="#E4DAC9" mood={mood} inkThickness={0.03} texture="airport_tile" texRepeat={[2, 24]} />
          <InkedBox args={[4.2, 0.16, 76]} position={[5.7, 0.06, -14]} color="#E4DAC9" mood={mood} inkThickness={0.03} texture="airport_tile" texRepeat={[2, 24]} />

          <Townhouse position={[-6.8, 0.12, -4.8]} rotationY={Math.PI * 0.5} width={4.6} height={6.8} depth={4.2} wallColor="#F08A6C" roofColor="#596187" awningColor="#4DB6AC" mood={mood} brick />
          <Townhouse position={[-6.8, 0.12, -10.0]} rotationY={Math.PI * 0.5} width={4.8} height={8.2} depth={4.4} wallColor="#F4C768" roofColor="#A6535A" awningColor="#5C7AEA" mood={mood} />
          <Townhouse position={[-6.8, 0.12, -15.6]} rotationY={Math.PI * 0.5} width={5.0} height={7.4} depth={4.4} wallColor="#7BC8C2" roofColor="#4E587D" awningColor="#F27D65" mood={mood} brick />

          <Townhouse position={[6.8, 0.12, -5.2]} rotationY={-Math.PI * 0.5} width={4.6} height={7.2} depth={4.2} wallColor="#78C2B8" roofColor="#B35B4C" awningColor="#F2B84B" mood={mood} />
          <Townhouse position={[6.8, 0.12, -10.6]} rotationY={-Math.PI * 0.5} width={4.8} height={6.4} depth={4.4} wallColor="#F4E3C9" roofColor="#58628A" awningColor="#E86F5C" mood={mood} brick />
          <Townhouse position={[6.8, 0.12, -16.2]} rotationY={-Math.PI * 0.5} width={5.0} height={8.6} depth={4.4} wallColor="#EC8C74" roofColor="#545B82" awningColor="#68B89E" mood={mood} />

          <StylizedTree position={[-4.0, 0.12, -2.5]} scale={0.95} mood={mood} />
          <StylizedTree position={[4.1, 0.12, -7.8]} scale={1.08} mood={mood} />
          <Lamppost position={[3.8, 0.12, -2.2]} mood={mood} />
          <Lamppost position={[-3.8, 0.12, -7.6]} mood={mood} />

          <InkedCloud position={[-7 + frame * 0.01, 15, -36]} scale={1.5} mood={mood} />
          <InkedCloud position={[6 + frame * 0.008, 17, -42]} scale={1.7} mood={mood} />
        </group>
      )}
    </group>
  );
};
