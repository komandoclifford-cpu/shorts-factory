import * as THREE from "three";
import type { LightMood } from "../types";

export interface MoodPalette {
  /** Sky zenith color */
  skyTop: string;
  /** Sky mid color */
  skyMid: string;
  /** Sky horizon color (matched to atmospheric fog) */
  skyHorizon: string;
  fogNear: number;
  fogFar: number;
  /** Warm directional key light color */
  sunColor: string;
  sunIntensity: number;
  sunPos: [number, number, number];
  /** Cool blue/purple shadow & hemisphere fill (never muddy brown or pure black) */
  hemiSky: string;
  hemiGround: string;
  hemiIntensity: number;
  /** Linear RGB multiplier for lit surfaces in two-tone shader */
  litMul: [number, number, number];
  /** Linear RGB multiplier for shadowed surfaces (cool violet-blue tint) */
  shadeMul: [number, number, number];
  /** Minimum cool shadow lift so shadows NEVER crush to pure black */
  shadeLift: [number, number, number];
  /** Subtle tint applied to Pip's 2D character rig */
  charTint: string;
  /** Ground contact shadow tint under Pip */
  contactShadow: string;
  /** World ink outline color (crisp near-black) */
  inkColor: string;
}

export const MOOD_PALETTES: Record<LightMood, MoodPalette> = {
  day: {
    skyTop: "#3E7FD2",
    skyMid: "#7AAEE8",
    skyHorizon: "#C4DCF5",
    fogNear: 18,
    fogFar: 92,
    sunColor: "#FFF3DC",
    sunIntensity: 2.35,
    sunPos: [14, 18, 12],
    hemiSky: "#D4E8FF",
    hemiGround: "#6E74A6",
    hemiIntensity: 0.95,
    litMul: [1.18, 1.13, 1.03],
    shadeMul: [0.46, 0.47, 0.64],
    shadeLift: [0.06, 0.07, 0.14],
    charTint: "#FFFDF8",
    contactShadow: "#2E3056",
    inkColor: "#0B0A0C",
  },
  golden: {
    skyTop: "#6A4F8C",
    skyMid: "#D8897E",
    skyHorizon: "#FFD08A",
    fogNear: 18,
    fogFar: 88,
    sunColor: "#FFB86C",
    sunIntensity: 2.6,
    sunPos: [-12, 8, -14],
    hemiSky: "#F2C1B8",
    hemiGround: "#4A4882",
    hemiIntensity: 0.9,
    litMul: [1.26, 0.96, 0.72],
    shadeMul: [0.36, 0.35, 0.62],
    shadeLift: [0.07, 0.06, 0.16],
    charTint: "#FFE8CF",
    contactShadow: "#2D2954",
    inkColor: "#0B0A0C",
  },
  night: {
    skyTop: "#1C244D",
    skyMid: "#2F3D73",
    skyHorizon: "#4C5E96",
    fogNear: 16,
    fogFar: 82,
    sunColor: "#FFE2A8",
    sunIntensity: 1.6,
    sunPos: [8, 14, 10],
    hemiSky: "#7088C8",
    hemiGround: "#313666",
    hemiIntensity: 0.85,
    litMul: [1.02, 0.98, 0.92],
    shadeMul: [0.34, 0.38, 0.62],
    shadeLift: [0.06, 0.08, 0.17],
    charTint: "#DCE6FF",
    contactShadow: "#1D2042",
    inkColor: "#0B0A0C",
  },
};

const stylizedMaterialCache = new Map<string, THREE.MeshStandardMaterial>();
const inkMaterialCache = new Map<string, THREE.MeshBasicMaterial>();
const lineMaterialCache = new Map<string, THREE.LineBasicMaterial>();

export function getInkMaterial(colorHex: string): THREE.MeshBasicMaterial {
  let m = inkMaterialCache.get(colorHex);
  if (!m) {
    m = new THREE.MeshBasicMaterial({ color: colorHex, side: THREE.BackSide });
    inkMaterialCache.set(colorHex, m);
  }
  return m;
}

export function getLineMaterial(colorHex: string): THREE.LineBasicMaterial {
  let m = lineMaterialCache.get(colorHex);
  if (!m) {
    m = new THREE.LineBasicMaterial({ color: colorHex });
    lineMaterialCache.set(colorHex, m);
  }
  return m;
}

/**
 * Creates (or returns cached) stylized two-tone inked world material with warm
 * directional key light and cool blue/purple shadows (never pure black or muddy brown).
 */
export function createStylizedMaterial(
  colorHex: string,
  mood: LightMood,
  options?: { flatShading?: boolean; roughness?: number; emissive?: string; emissiveIntensity?: number }
): THREE.MeshStandardMaterial {
  const flat = options?.flatShading ?? false;
  const rough = options?.roughness ?? 0.88;
  const em = options?.emissive ?? "";
  const emI = options?.emissiveIntensity ?? 0;
  const cacheKey = `${mood}|${colorHex}|${flat}|${rough}|${em}|${emI}`;
  const cached = stylizedMaterialCache.get(cacheKey);
  if (cached) return cached;

  const palette = MOOD_PALETTES[mood];
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(colorHex),
    roughness: rough,
    metalness: 0.02,
    flatShading: flat,
    emissive: em ? new THREE.Color(em) : new THREE.Color("#000000"),
    emissiveIntensity: emI,
  });

  // Inject stylized warm-key / cool-purple-shadow two-tone shader patch
  // Compatible with Three.js 0.169 and SwiftShader WebGL2
  const sunDir = new THREE.Vector3(...palette.sunPos).normalize();
  const litVec = new THREE.Vector3(...palette.litMul);
  const shadeVec = new THREE.Vector3(...palette.shadeMul);
  const liftVec = new THREE.Vector3(...palette.shadeLift);

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uSunDir = { value: sunDir };
    shader.uniforms.uLitMul = { value: litVec };
    shader.uniforms.uShadeMul = { value: shadeVec };
    shader.uniforms.uShadeLift = { value: liftVec };

    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        `#include <common>
varying vec3 vWorldNormalSty;`
      )
      .replace(
        "#include <worldpos_vertex>",
        `#include <worldpos_vertex>
vWorldNormalSty = normalize(mat3(modelMatrix) * objectNormal);`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>
uniform vec3 uSunDir;
uniform vec3 uLitMul;
uniform vec3 uShadeMul;
uniform vec3 uShadeLift;
varying vec3 vWorldNormalSty;`
      )
      .replace(
        "#include <opaque_fragment>",
        `
vec3 nSty = normalize(vWorldNormalSty);
float ndlSty = dot(nSty, normalize(uSunDir));
float bandSty = smoothstep(-0.08, 0.24, ndlSty);
float upSty = 0.5 + 0.5 * nSty.y;
vec3 styTone = mix(uShadeMul, uLitMul, bandSty) * mix(0.88, 1.04, upSty);
vec3 styFinal = diffuseColor.rgb * styTone + uShadeLift * (1.0 - bandSty) + totalEmissiveRadiance;
outgoingLight = mix(outgoingLight, styFinal, 0.78);
#include <opaque_fragment>`
      );
  };

  mat.customProgramCacheKey = () => `sty_toon_${mood}`;
  stylizedMaterialCache.set(cacheKey, mat);
  return mat;
}
