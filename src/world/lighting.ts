import * as THREE from "three";
import type { LightMood, MoodBeat } from "../types";
import { getSurfaceTexture, type SurfaceTextureKind } from "./textures";

export interface MoodPalette {
  skyTop: string;
  skyMid: string;
  skyHorizon: string;
  fogNear: number;
  fogFar: number;
  sunColor: string;
  sunIntensity: number;
  sunPos: [number, number, number];
  hemiSky: string;
  hemiGround: string;
  hemiIntensity: number;
  litMul: [number, number, number];
  shadeMul: [number, number, number];
  shadeLift: [number, number, number];
  charTint: string;
  contactShadow: string;
  inkColor: string;
}

export const MOOD_PALETTES: Record<LightMood, MoodPalette> = {
  day: {
    // Warm sunlit directional key + vibrant sky + cool blue-purple cast shadows (no pure black)
    skyTop: "#3680DA",
    skyMid: "#78B2F0",
    skyHorizon: "#CDE4FA",
    fogNear: 20,
    fogFar: 95,
    sunColor: "#FFF1D4",
    sunIntensity: 2.55,
    sunPos: [14, 18, 12],
    hemiSky: "#E0F0FF",
    hemiGround: "#6A72B0",
    hemiIntensity: 1.0,
    litMul: [1.22, 1.15, 1.02],
    shadeMul: [0.46, 0.48, 0.69],
    shadeLift: [0.06, 0.08, 0.16],
    charTint: "#FFFFFF",
    contactShadow: "#2E3360",
    inkColor: "#0B0A0C",
  },
  golden: {
    skyTop: "#5F4A92",
    skyMid: "#DF8A7A",
    skyHorizon: "#FFD28E",
    fogNear: 18,
    fogFar: 88,
    sunColor: "#FFBC6E",
    sunIntensity: 2.7,
    sunPos: [-12, 10, 14],
    hemiSky: "#F7C9BC",
    hemiGround: "#4B488C",
    hemiIntensity: 0.95,
    litMul: [1.26, 0.98, 0.74],
    shadeMul: [0.38, 0.37, 0.66],
    shadeLift: [0.07, 0.07, 0.18],
    charTint: "#FFF0DC",
    contactShadow: "#2E2A5C",
    inkColor: "#0B0A0C",
  },
  night: {
    // Dramatic deep night-blue detective atmosphere with warm spotlight accent (never crushed black)
    skyTop: "#131F48",
    skyMid: "#1F3168",
    skyHorizon: "#31498A",
    fogNear: 14,
    fogFar: 62,
    sunColor: "#FFCC70",
    sunIntensity: 2.15,
    sunPos: [6, 12, 10],
    hemiSky: "#5E7CC4",
    hemiGround: "#263064",
    hemiIntensity: 0.92,
    litMul: [1.08, 0.96, 0.84],
    shadeMul: [0.28, 0.35, 0.64],
    shadeLift: [0.06, 0.10, 0.22],
    charTint: "#EAF0FF",
    contactShadow: "#182048",
    inkColor: "#0B0A0C",
  },
};

/** Evaluates active mood (and smooth blend factor) from optional moodBeats timeline */
export function evaluateMood(
  frame: number,
  defaultMood: LightMood,
  moodBeats: MoodBeat[] = []
): { mood: LightMood; prevMood: LightMood; blend: number } {
  if (!moodBeats || moodBeats.length === 0) {
    return { mood: defaultMood, prevMood: defaultMood, blend: 1 };
  }
  const sorted = [...moodBeats].sort((a, b) => a.frame - b.frame);
  let idx = -1;
  for (let i = 0; i < sorted.length; i++) {
    if (sorted[i].frame <= frame) idx = i;
    else break;
  }
  if (idx < 0) {
    return { mood: defaultMood, prevMood: defaultMood, blend: 1 };
  }
  const curr = sorted[idx];
  const prevMood = idx > 0 ? sorted[idx - 1].mood : defaultMood;
  const dur = curr.transitionFrames ?? 24;
  if (dur <= 0 || curr.mood === prevMood) {
    return { mood: curr.mood, prevMood: curr.mood, blend: 1 };
  }
  const t = Math.max(0, Math.min(1, (frame - curr.frame) / dur));
  const smooth = t * t * (3 - 2 * t);
  return { mood: curr.mood, prevMood, blend: smooth };
}

function lerpHex(a: string, b: string, t: number): string {
  const ca = new THREE.Color(a);
  const cb = new THREE.Color(b);
  ca.lerp(cb, t);
  return "#" + ca.getHexString();
}

export function getBlendedPalette(
  prevMood: LightMood,
  mood: LightMood,
  blend: number
): MoodPalette {
  if (prevMood === mood || blend >= 0.999) return MOOD_PALETTES[mood];
  if (blend <= 0.001) return MOOD_PALETTES[prevMood];
  const a = MOOD_PALETTES[prevMood];
  const b = MOOD_PALETTES[mood];
  const L = (x: number, y: number) => x + (y - x) * blend;
  const LV = (u: [number, number, number], v: [number, number, number]): [number, number, number] => [
    L(u[0], v[0]),
    L(u[1], v[1]),
    L(u[2], v[2]),
  ];
  return {
    skyTop: lerpHex(a.skyTop, b.skyTop, blend),
    skyMid: lerpHex(a.skyMid, b.skyMid, blend),
    skyHorizon: lerpHex(a.skyHorizon, b.skyHorizon, blend),
    fogNear: L(a.fogNear, b.fogNear),
    fogFar: L(a.fogFar, b.fogFar),
    sunColor: lerpHex(a.sunColor, b.sunColor, blend),
    sunIntensity: L(a.sunIntensity, b.sunIntensity),
    sunPos: LV(a.sunPos, b.sunPos),
    hemiSky: lerpHex(a.hemiSky, b.hemiSky, blend),
    hemiGround: lerpHex(a.hemiGround, b.hemiGround, blend),
    hemiIntensity: L(a.hemiIntensity, b.hemiIntensity),
    litMul: LV(a.litMul, b.litMul),
    shadeMul: LV(a.shadeMul, b.shadeMul),
    shadeLift: LV(a.shadeLift, b.shadeLift),
    charTint: lerpHex(a.charTint, b.charTint, blend),
    contactShadow: lerpHex(a.contactShadow, b.contactShadow, blend),
    inkColor: b.inkColor,
  };
}

/** Shared live uniforms updated once per frame so every stylized material transitions lighting together */
export const LIVE_TONE_UNIFORMS = {
  uSunDir: { value: new THREE.Vector3(14, 18, 12).normalize() },
  uLitMul: { value: new THREE.Vector3(1.22, 1.15, 1.02) },
  uShadeMul: { value: new THREE.Vector3(0.46, 0.48, 0.69) },
  uShadeLift: { value: new THREE.Vector3(0.06, 0.08, 0.16) },
};

export function syncLiveToneUniforms(palette: MoodPalette): void {
  LIVE_TONE_UNIFORMS.uSunDir.value.set(...palette.sunPos).normalize();
  LIVE_TONE_UNIFORMS.uLitMul.value.set(...palette.litMul);
  LIVE_TONE_UNIFORMS.uShadeMul.value.set(...palette.shadeMul);
  LIVE_TONE_UNIFORMS.uShadeLift.value.set(...palette.shadeLift);
}

const stylizedMaterialCache = new Map<string, THREE.MeshLambertMaterial>();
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
 * Creates (or returns cached) stylized two-tone inked world material using fast
 * MeshLambertMaterial + live warm-key / cool-shadow toon shader and procedural
 * hand-painted canvas textures (identical look, ~3x faster in CPU SwiftShader).
 */
export function createStylizedMaterial(
  colorHex: string,
  _mood: LightMood,
  options?: {
    flatShading?: boolean;
    roughness?: number;
    emissive?: string;
    emissiveIntensity?: number;
    texture?: SurfaceTextureKind;
    texRepeat?: [number, number];
  }
): THREE.MeshLambertMaterial {
  const flat = options?.flatShading ?? false;
  const em = options?.emissive ?? "";
  const emI = options?.emissiveIntensity ?? 0;
  const texKind = options?.texture ?? "";
  const repX = options?.texRepeat?.[0] ?? 2;
  const repY = options?.texRepeat?.[1] ?? 2;

  const cacheKey = `${colorHex}|${flat}|${em}|${emI}|${texKind}|${repX}x${repY}`;
  const cached = stylizedMaterialCache.get(cacheKey);
  if (cached) return cached;

  const map = texKind ? getSurfaceTexture(texKind, colorHex, repX, repY) : undefined;

  const mat = new THREE.MeshLambertMaterial({
    color: new THREE.Color(colorHex),
    map,
    flatShading: flat,
    emissive: em ? new THREE.Color(em) : new THREE.Color("#000000"),
    emissiveIntensity: emI,
  });

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uSunDir = LIVE_TONE_UNIFORMS.uSunDir;
    shader.uniforms.uLitMul = LIVE_TONE_UNIFORMS.uLitMul;
    shader.uniforms.uShadeMul = LIVE_TONE_UNIFORMS.uShadeMul;
    shader.uniforms.uShadeLift = LIVE_TONE_UNIFORMS.uShadeLift;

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
vec3 styTone = mix(uShadeMul, uLitMul, bandSty) * mix(0.88, 1.06, upSty);
vec3 styFinal = diffuseColor.rgb * styTone + uShadeLift * (1.0 - bandSty) + totalEmissiveRadiance;
outgoingLight = mix(outgoingLight, styFinal, 0.84);
#include <opaque_fragment>`
      );
  };

  mat.customProgramCacheKey = () => `sty_lambert_toon_${texKind ? "tex" : "solid"}`;
  stylizedMaterialCache.set(cacheKey, mat);
  return mat;
}
