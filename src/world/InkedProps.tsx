import React, { useEffect, useMemo } from "react";
import * as THREE from "three";
import type { LightMood } from "../types";
import { createStylizedMaterial, getInkMaterial, getLineMaterial, MOOD_PALETTES } from "./lighting";
import { getSignTexture, type SurfaceTextureKind } from "./textures";

interface InkedBaseProps {
  position?: [number, number, number];
  rotation?: [number, number, number];
  scale?: [number, number, number] | number;
  color: string;
  mood: LightMood;
  inkThickness?: number;
  showEdges?: boolean;
  edgeAngle?: number;
  emissive?: string;
  emissiveIntensity?: number;
  texture?: SurfaceTextureKind;
  texRepeat?: [number, number];
}

interface InkedBoxProps extends InkedBaseProps {
  args: [number, number, number];
}

export const InkedBox: React.FC<InkedBoxProps> = ({
  args,
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  scale = 1,
  color,
  mood,
  inkThickness = 0.045,
  showEdges = true,
  edgeAngle = 25,
  emissive,
  emissiveIntensity,
  texture,
  texRepeat,
}) => {
  const palette = MOOD_PALETTES[mood];
  const [w, h, d] = args;
  const repX = texRepeat?.[0] ?? 2;
  const repY = texRepeat?.[1] ?? 2;

  const { geo, edgesGeo, mat, inkMat, lineMat } = useMemo(() => {
    const g = new THREE.BoxGeometry(w, h, d);
    const e = new THREE.EdgesGeometry(g, edgeAngle);
    const m = createStylizedMaterial(color, mood, {
      emissive,
      emissiveIntensity,
      texture,
      texRepeat: [repX, repY],
    });
    const im = getInkMaterial(palette.inkColor);
    const lm = getLineMaterial(palette.inkColor);
    return { geo: g, edgesGeo: e, mat: m, inkMat: im, lineMat: lm };
  }, [w, h, d, color, mood, edgeAngle, palette.inkColor, emissive, emissiveIntensity, texture, repX, repY]);

  useEffect(() => {
    return () => {
      geo.dispose();
      edgesGeo.dispose();
    };
  }, [geo, edgesGeo]);

  const sx = (w + inkThickness * 2) / w;
  const sy = (h + inkThickness * 2) / h;
  const sz = (d + inkThickness * 2) / d;

  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh geometry={geo} material={mat} />
      {inkThickness > 0 && <mesh geometry={geo} material={inkMat} scale={[sx, sy, sz]} />}
      {showEdges && <lineSegments geometry={edgesGeo} material={lineMat} />}
    </group>
  );
};

interface InkedCylinderProps extends InkedBaseProps {
  args: [number, number, number, number?];
}

export const InkedCylinder: React.FC<InkedCylinderProps> = ({
  args,
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  scale = 1,
  color,
  mood,
  inkThickness = 0.035,
  showEdges = true,
  edgeAngle = 32,
  emissive,
  emissiveIntensity,
  texture,
  texRepeat,
}) => {
  const palette = MOOD_PALETTES[mood];
  const [rt, rb, h, segs = 12] = args;
  const repX = texRepeat?.[0] ?? 2;
  const repY = texRepeat?.[1] ?? 2;

  const { geo, edgesGeo, mat, inkMat, lineMat } = useMemo(() => {
    const g = new THREE.CylinderGeometry(rt, rb, h, segs);
    const e = new THREE.EdgesGeometry(g, edgeAngle);
    const m = createStylizedMaterial(color, mood, {
      flatShading: !texture,
      emissive,
      emissiveIntensity,
      texture,
      texRepeat: [repX, repY],
    });
    const im = getInkMaterial(palette.inkColor);
    const lm = getLineMaterial(palette.inkColor);
    return { geo: g, edgesGeo: e, mat: m, inkMat: im, lineMat: lm };
  }, [rt, rb, h, segs, color, mood, edgeAngle, palette.inkColor, emissive, emissiveIntensity, texture, repX, repY]);

  useEffect(() => {
    return () => {
      geo.dispose();
      edgesGeo.dispose();
    };
  }, [geo, edgesGeo]);

  const maxR = Math.max(rt, rb, 0.05);
  const sr = (maxR + inkThickness) / maxR;
  const sh = (h + inkThickness * 1.5) / h;

  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh geometry={geo} material={mat} />
      {inkThickness > 0 && <mesh geometry={geo} material={inkMat} scale={[sr, sh, sr]} />}
      {showEdges && <lineSegments geometry={edgesGeo} material={lineMat} />}
    </group>
  );
};

interface InkedSphereProps extends InkedBaseProps {
  radius: number;
  detail?: number;
  uvSphere?: boolean;
}

export const InkedSphere: React.FC<InkedSphereProps> = ({
  radius,
  detail = 1,
  uvSphere = false,
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  scale = 1,
  color,
  mood,
  inkThickness = 0.045,
  texture,
  texRepeat,
}) => {
  const palette = MOOD_PALETTES[mood];
  const repX = texRepeat?.[0] ?? 2;
  const repY = texRepeat?.[1] ?? 2;

  const { geo, mat, inkMat } = useMemo(() => {
    const g = uvSphere
      ? new THREE.SphereGeometry(radius, 24, 16)
      : new THREE.IcosahedronGeometry(radius, detail);
    const m = createStylizedMaterial(color, mood, {
      flatShading: !uvSphere && !texture,
      texture,
      texRepeat: [repX, repY],
    });
    const im = getInkMaterial(palette.inkColor);
    return { geo: g, mat: m, inkMat: im };
  }, [radius, detail, uvSphere, color, mood, palette.inkColor, texture, repX, repY]);

  useEffect(() => {
    return () => {
      geo.dispose();
    };
  }, [geo]);

  const s = (radius + inkThickness) / radius;

  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh geometry={geo} material={mat} />
      {inkThickness > 0 && <mesh geometry={geo} material={inkMat} scale={[s, s, s]} />}
    </group>
  );
};

/** Crisp unlit 3D inked signboard / pop-up badge / ticket / rubber stamp */
export const InkedSign: React.FC<{
  text: string;
  subtext?: string;
  bg?: string;
  fg?: string;
  border?: string;
  transparentBg?: boolean;
  stampStyle?: boolean;
  size: [number, number];
  position?: [number, number, number];
  rotation?: [number, number, number];
  scale?: number;
}> = ({
  text,
  subtext,
  bg,
  fg,
  border,
  transparentBg,
  stampStyle,
  size,
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  scale = 1,
}) => {
  const tex = useMemo(
    () =>
      getSignTexture({
        text,
        subtext,
        bg,
        fg,
        border,
        transparentBg,
        stampStyle,
      }),
    [text, subtext, bg, fg, border, transparentBg, stampStyle]
  );

  return (
    <mesh position={position} rotation={rotation} scale={scale}>
      <planeGeometry args={size} />
      <meshBasicMaterial
        map={tex}
        transparent
        alphaTest={0.08}
        fog={false}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
};

/** Fluffy inked cartoon cloud cluster for sky depth */
export const InkedCloud: React.FC<{
  position: [number, number, number];
  scale?: number;
  mood: LightMood;
}> = ({ position, scale = 1, mood }) => {
  const col = mood === "night" ? "#4C629E" : mood === "golden" ? "#FFD6B0" : "#FDFBF6";
  return (
    <group position={position} scale={scale}>
      <InkedSphere radius={1.2} detail={1} position={[0, 0, 0]} color={col} mood={mood} inkThickness={0.05} />
      <InkedSphere radius={0.92} detail={1} position={[1.0, -0.18, 0.1]} color={col} mood={mood} inkThickness={0.045} />
      <InkedSphere radius={0.86} detail={1} position={[-0.98, -0.2, -0.05]} color={col} mood={mood} inkThickness={0.045} />
    </group>
  );
};
