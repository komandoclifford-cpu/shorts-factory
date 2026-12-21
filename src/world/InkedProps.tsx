import React, { useEffect, useMemo } from "react";
import * as THREE from "three";
import type { LightMood } from "../types";
import { createStylizedMaterial, getInkMaterial, getLineMaterial, MOOD_PALETTES } from "./lighting";

interface InkedBaseProps {
  position?: [number, number, number];
  rotation?: [number, number, number];
  scale?: [number, number, number] | number;
  color: string;
  mood: LightMood;
  /** Thickness of inverted-hull silhouette shell in world units */
  inkThickness?: number;
  /** Show architectural crease lines via EdgesGeometry */
  showEdges?: boolean;
  edgeAngle?: number;
  emissive?: string;
  emissiveIntensity?: number;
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
}) => {
  const palette = MOOD_PALETTES[mood];
  const [w, h, d] = args;

  const { geo, edgesGeo, mat, inkMat, lineMat } = useMemo(() => {
    const g = new THREE.BoxGeometry(w, h, d);
    const e = new THREE.EdgesGeometry(g, edgeAngle);
    const m = createStylizedMaterial(color, mood, { emissive, emissiveIntensity });
    const im = getInkMaterial(palette.inkColor);
    const lm = getLineMaterial(palette.inkColor);
    return { geo: g, edgesGeo: e, mat: m, inkMat: im, lineMat: lm };
  }, [w, h, d, color, mood, edgeAngle, palette.inkColor, emissive, emissiveIntensity]);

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
      <mesh geometry={geo} material={mat} castShadow receiveShadow />
      {inkThickness > 0 && (
        <mesh geometry={geo} material={inkMat} scale={[sx, sy, sz]} />
      )}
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
}) => {
  const palette = MOOD_PALETTES[mood];
  const [rt, rb, h, segs = 10] = args;

  const { geo, edgesGeo, mat, inkMat, lineMat } = useMemo(() => {
    const g = new THREE.CylinderGeometry(rt, rb, h, segs);
    const e = new THREE.EdgesGeometry(g, edgeAngle);
    const m = createStylizedMaterial(color, mood, { flatShading: true });
    const im = getInkMaterial(palette.inkColor);
    const lm = getLineMaterial(palette.inkColor);
    return { geo: g, edgesGeo: e, mat: m, inkMat: im, lineMat: lm };
  }, [rt, rb, h, segs, color, mood, edgeAngle, palette.inkColor]);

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
      <mesh geometry={geo} material={mat} castShadow receiveShadow />
      {inkThickness > 0 && (
        <mesh geometry={geo} material={inkMat} scale={[sr, sh, sr]} />
      )}
      {showEdges && <lineSegments geometry={edgesGeo} material={lineMat} />}
    </group>
  );
};

interface InkedSphereProps extends InkedBaseProps {
  radius: number;
  detail?: number;
}

export const InkedSphere: React.FC<InkedSphereProps> = ({
  radius,
  detail = 1,
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  scale = 1,
  color,
  mood,
  inkThickness = 0.045,
}) => {
  const palette = MOOD_PALETTES[mood];

  const { geo, mat, inkMat } = useMemo(() => {
    const g = new THREE.IcosahedronGeometry(radius, detail);
    const m = createStylizedMaterial(color, mood, { flatShading: true });
    const im = getInkMaterial(palette.inkColor);
    return { geo: g, mat: m, inkMat: im };
  }, [radius, detail, color, mood, palette.inkColor]);

  useEffect(() => {
    return () => {
      geo.dispose();
    };
  }, [geo]);

  const s = (radius + inkThickness) / radius;

  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh geometry={geo} material={mat} castShadow receiveShadow />
      {inkThickness > 0 && <mesh geometry={geo} material={inkMat} scale={[s, s, s]} />}
    </group>
  );
};
