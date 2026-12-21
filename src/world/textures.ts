import * as THREE from "three";

export type SurfaceTextureKind =
  | "plaster"
  | "brick"
  | "airport_tile"
  | "brushed_metal"
  | "wood"
  | "cobblestone"
  | "corkboard"
  | "leather"
  | "carpet"
  | "globe_map";

const surfaceCache = new Map<string, THREE.CanvasTexture>();
const signCache = new Map<string, THREE.CanvasTexture>();
let contactShadowTex: THREE.CanvasTexture | null = null;

/** Deterministic pseudo-random generator for clean frame-consistent painted grain */
function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hashStr(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

/**
 * Generates and caches lightweight 256x256 procedural hand-painted canvas textures
 * so every 3D surface looks rich, textured, and stylized while keeping public/ tiny.
 */
export function getSurfaceTexture(
  kind: SurfaceTextureKind,
  baseHex: string,
  repeatX = 2,
  repeatY = 2
): THREE.CanvasTexture {
  const key = `${kind}|${baseHex}|${repeatX}x${repeatY}`;
  const existing = surfaceCache.get(key);
  if (existing) return existing;

  const size = kind === "globe_map" ? 512 : 256;
  const c = document.createElement("canvas");
  c.width = size;
  c.height = size;
  const ctx = c.getContext("2d")!;
  const rand = mulberry32(hashStr(key));

  // Fill neutral base (Three.js multiplies by material color, OR we tint slightly around #FFFFFF
  // so the material's own color remains vivid & accurate!)
  ctx.fillStyle = "#F4F2EE";
  ctx.fillRect(0, 0, size, size);

  if (kind === "plaster") {
    for (let i = 0; i < 420; i++) {
      const x = rand() * size;
      const y = rand() * size;
      const rx = 10 + rand() * 34;
      const ry = 6 + rand() * 20;
      const light = rand() > 0.48;
      ctx.fillStyle = light ? "rgba(255,252,245,0.16)" : "rgba(52,46,78,0.09)";
      ctx.beginPath();
      ctx.ellipse(x, y, rx, ry, rand() * Math.PI, 0, Math.PI * 2);
      ctx.fill();
    }
    // Fine hand-painted speckle
    for (let i = 0; i < 500; i++) {
      ctx.fillStyle = rand() > 0.5 ? "rgba(255,255,255,0.12)" : "rgba(38,34,58,0.08)";
      ctx.fillRect(rand() * size, rand() * size, 2, 2);
    }
  } else if (kind === "brick") {
    const rows = 8;
    const cols = 4;
    const rh = size / rows;
    const cw = size / cols;
    ctx.fillStyle = "#DDD6CE";
    ctx.fillRect(0, 0, size, size);
    for (let r = 0; r < rows; r++) {
      const offset = (r % 2) * (cw * 0.5);
      for (let col = -1; col <= cols; col++) {
        const shade = 225 + Math.floor(rand() * 30);
        const warm = Math.floor(rand() * 14);
        ctx.fillStyle = `rgb(${Math.min(255, shade + warm)}, ${shade}, ${Math.max(200, shade - 8)})`;
        ctx.fillRect(col * cw + offset + 3, r * rh + 3, cw - 6, rh - 6);
        // Subtle top highlight & bottom mortar tint
        ctx.fillStyle = "rgba(40,36,62,0.14)";
        ctx.fillRect(col * cw + offset + 3, r * rh + rh - 6, cw - 6, 3);
      }
    }
  } else if (kind === "airport_tile") {
    const grid = 4;
    const step = size / grid;
    ctx.fillStyle = "#FAF8F4";
    ctx.fillRect(0, 0, size, size);
    for (let gx = 0; gx < grid; gx++) {
      for (let gy = 0; gy < grid; gy++) {
        const v = 240 + Math.floor(rand() * 14);
        ctx.fillStyle = `rgb(${v}, ${v}, ${Math.min(255, v + 3)})`;
        ctx.fillRect(gx * step + 2, gy * step + 2, step - 4, step - 4);
      }
    }
    // Crisp terrazzo speckles
    for (let i = 0; i < 240; i++) {
      ctx.fillStyle = rand() > 0.5 ? "rgba(75,85,125,0.14)" : "rgba(180,160,130,0.16)";
      ctx.fillRect(rand() * size, rand() * size, 3, 3);
    }
    // Tile grout seams
    ctx.strokeStyle = "rgba(58,64,96,0.28)";
    ctx.lineWidth = 3;
    for (let i = 0; i <= grid; i++) {
      ctx.beginPath();
      ctx.moveTo(i * step, 0);
      ctx.lineTo(i * step, size);
      ctx.moveTo(0, i * step);
      ctx.lineTo(size, i * step);
      ctx.stroke();
    }
  } else if (kind === "brushed_metal") {
    const grad = ctx.createLinearGradient(0, 0, 0, size);
    grad.addColorStop(0, "#FFFFFF");
    grad.addColorStop(0.5, "#E4E8F0");
    grad.addColorStop(1, "#F6F8FC");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
    // Horizontal brushed streaks
    for (let y = 0; y < size; y += 2) {
      const a = 0.04 + rand() * 0.09;
      ctx.fillStyle = rand() > 0.5 ? `rgba(255,255,255,${a})` : `rgba(54,64,98,${a})`;
      ctx.fillRect(0, y, size, 1.5);
    }
    // Panel seam & aircraft rivets
    ctx.strokeStyle = "rgba(42,48,74,0.34)";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(0, size * 0.5);
    ctx.lineTo(size, size * 0.5);
    ctx.moveTo(size * 0.5, 0);
    ctx.lineTo(size * 0.5, size);
    ctx.stroke();
    ctx.fillStyle = "rgba(42,48,74,0.42)";
    for (let x = 14; x < size; x += 28) {
      ctx.beginPath();
      ctx.arc(x, size * 0.5 - 8, 2.2, 0, Math.PI * 2);
      ctx.arc(x, size * 0.5 + 8, 2.2, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (kind === "wood") {
    const planks = 6;
    const ph = size / planks;
    for (let p = 0; p < planks; p++) {
      const y0 = p * ph;
      const shade = 224 + Math.floor(rand() * 26);
      ctx.fillStyle = `rgb(${shade}, ${shade - 8}, ${shade - 18})`;
      ctx.fillRect(0, y0, size, ph);
      // Organic wood grain lines
      for (let g = 0; g < 16; g++) {
        ctx.strokeStyle = rand() > 0.5 ? "rgba(72,44,24,0.16)" : "rgba(255,244,226,0.16)";
        ctx.lineWidth = 1 + rand() * 2;
        const gy = y0 + 4 + rand() * (ph - 8);
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.bezierCurveTo(
          size * 0.33,
          gy + (rand() - 0.5) * 8,
          size * 0.66,
          gy + (rand() - 0.5) * 8,
          size,
          gy
        );
        ctx.stroke();
      }
      // Crisp dark plank gap seam
      ctx.fillStyle = "rgba(28,22,38,0.48)";
      ctx.fillRect(0, y0, size, 3);
    }
  } else if (kind === "cobblestone") {
    ctx.fillStyle = "#B8B5C4"; // cool mortar base
    ctx.fillRect(0, 0, size, size);
    const rows = 8;
    const cols = 6;
    const rh = size / rows;
    const cw = size / cols;
    for (let r = 0; r < rows; r++) {
      const shift = (r % 2) * (cw * 0.5);
      for (let col = -1; col <= cols; col++) {
        const x = col * cw + shift + 3;
        const y = r * rh + 3;
        const v = 218 + Math.floor(rand() * 34);
        ctx.fillStyle = `rgb(${v}, ${v - 2}, ${Math.min(255, v + 8)})`;
        ctx.beginPath();
        ctx.roundRect(x, y, cw - 6, rh - 6, 7);
        ctx.fill();
        ctx.strokeStyle = "rgba(38,34,58,0.42)";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    }
  } else if (kind === "corkboard") {
    ctx.fillStyle = "#F0DEC6";
    ctx.fillRect(0, 0, size, size);
    for (let i = 0; i < 1400; i++) {
      const x = rand() * size;
      const y = rand() * size;
      const r = 1.5 + rand() * 4.5;
      const pick = rand();
      ctx.fillStyle =
        pick < 0.35
          ? "rgba(110,68,36,0.22)"
          : pick < 0.7
          ? "rgba(255,244,224,0.24)"
          : "rgba(62,40,26,0.16)";
      ctx.beginPath();
      ctx.ellipse(x, y, r, r * 0.7, rand() * Math.PI, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (kind === "leather") {
    ctx.fillStyle = "#EAE6E2";
    ctx.fillRect(0, 0, size, size);
    // Quilted diamond stitch pattern for plush first-class seats
    ctx.strokeStyle = "rgba(38,32,54,0.26)";
    ctx.lineWidth = 2.5;
    const step = 64;
    for (let i = -size; i < size * 2; i += step) {
      ctx.beginPath();
      ctx.moveTo(i, 0);
      ctx.lineTo(i + size, size);
      ctx.moveTo(i + size, 0);
      ctx.lineTo(i, size);
      ctx.stroke();
    }
    // Subtle leather sheen highlights inside diamonds
    for (let x = 0; x < size; x += step) {
      for (let y = 0; y < size; y += step) {
        ctx.fillStyle = "rgba(255,255,255,0.18)";
        ctx.beginPath();
        ctx.arc(x + step * 0.5, y + step * 0.5, 14, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  } else if (kind === "carpet") {
    ctx.fillStyle = "#E6E4EC";
    ctx.fillRect(0, 0, size, size);
    for (let y = 0; y < size; y += 6) {
      for (let x = 0; x < size; x += 6) {
        const dark = (x / 6 + y / 6) % 2 === 0;
        ctx.fillStyle = dark ? "rgba(44,46,82,0.14)" : "rgba(255,255,255,0.14)";
        ctx.fillRect(x, y, 5, 5);
      }
    }
  } else if (kind === "globe_map") {
    // Rich hand-painted ocean + inked cartoon continents for Beat 4 globe
    ctx.fillStyle = "#3BA4E0";
    ctx.fillRect(0, 0, size, size);
    // Subtle latitude/longitude grid lines
    ctx.strokeStyle = "rgba(255,255,255,0.20)";
    ctx.lineWidth = 2;
    for (let i = 1; i < 8; i++) {
      ctx.beginPath();
      ctx.moveTo((size / 8) * i, 0);
      ctx.lineTo((size / 8) * i, size);
      ctx.moveTo(0, (size / 8) * i);
      ctx.lineTo(size, (size / 8) * i);
      ctx.stroke();
    }
    // Stylized inked continents
    const blobs: Array<[number, number, number, number, string]> = [
      [115, 165, 78, 56, "#66C76E"], // North America
      [162, 315, 46, 76, "#75D16B"], // South America
      [285, 155, 62, 46, "#64C476"], // Europe
      [295, 290, 56, 74, "#E2C36B"], // Africa
      [395, 175, 86, 62, "#6AC76E"], // Asia
      [428, 345, 42, 32, "#E4A85C"], // Australia
    ];
    for (const [bx, by, rx, ry, col] of blobs) {
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.ellipse(bx, by, rx, ry, 0.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#16121C";
      ctx.lineWidth = 5;
      ctx.stroke();
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.needsUpdate = true;
  surfaceCache.set(key, tex);
  return tex;
}

/** Soft feathered elliptical shadow texture for grounded character/prop floor shadows */
export function getContactShadowTexture(): THREE.CanvasTexture {
  if (contactShadowTex) return contactShadowTex;
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext("2d")!;
  const grad = ctx.createRadialGradient(64, 64, 8, 64, 64, 60);
  grad.addColorStop(0, "rgba(38, 42, 82, 0.55)");
  grad.addColorStop(0.55, "rgba(38, 42, 82, 0.28)");
  grad.addColorStop(1, "rgba(38, 42, 82, 0.0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 128, 128);
  contactShadowTex = new THREE.CanvasTexture(c);
  contactShadowTex.needsUpdate = true;
  return contactShadowTex;
}

/**
 * Generates crisp unlit inked 2D sign/badge/ticket CanvasTextures for 3D props
 * (e.g., "$21M", "$250,000", "+1 FREE", "BAG ROTHSTEIN", "REVOKED", "10,000 FLIGHTS").
 */
export function getSignTexture(opts: {
  text: string;
  subtext?: string;
  bg?: string;
  fg?: string;
  border?: string;
  width?: number;
  height?: number;
  transparentBg?: boolean;
  stampStyle?: boolean;
}): THREE.CanvasTexture {
  const key = JSON.stringify(opts);
  const existing = signCache.get(key);
  if (existing) return existing;

  const w = opts.width ?? 512;
  const h = opts.height ?? 220;
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d")!;

  if (!opts.transparentBg) {
    ctx.fillStyle = opts.bg ?? "#FFF7E6";
    ctx.beginPath();
    ctx.roundRect(10, 10, w - 20, h - 20, 22);
    ctx.fill();

    ctx.strokeStyle = opts.border ?? "#16121C";
    ctx.lineWidth = opts.stampStyle ? 16 : 12;
    ctx.stroke();

    if (opts.stampStyle) {
      ctx.strokeStyle = opts.border ?? "#D92626";
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.roundRect(26, 26, w - 52, h - 52, 14);
      ctx.stroke();
    }
  }

  ctx.textAlign = "center";
  ctx.textBaseline = "middle";

  const mainFontSize = opts.subtext ? Math.round(h * 0.34) : Math.round(h * 0.44);
  ctx.font = `900 ${mainFontSize}px 'Montserrat', 'Arial Black', 'DejaVu Sans', sans-serif`;
  const mainY = opts.subtext ? h * 0.42 : h * 0.52;

  ctx.lineJoin = "round";
  ctx.lineWidth = Math.max(8, Math.round(mainFontSize * 0.16));
  ctx.strokeStyle = opts.stampStyle ? "#FFFFFF" : "#16121C";
  ctx.strokeText(opts.text, w * 0.5, mainY, w - 56);

  ctx.fillStyle = opts.fg ?? "#FFFFFF";
  ctx.fillText(opts.text, w * 0.5, mainY, w - 56);

  if (opts.subtext) {
    const subSize = Math.round(h * 0.2);
    ctx.font = `800 ${subSize}px 'Montserrat', 'Arial Black', 'DejaVu Sans', sans-serif`;
    ctx.fillStyle = opts.border ?? "#16121C";
    ctx.fillText(opts.subtext, w * 0.5, h * 0.77, w - 60);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  signCache.set(key, tex);
  return tex;
}
