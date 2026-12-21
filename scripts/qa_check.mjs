#!/usr/bin/env node
/**
 * Automated Visual QA Script (scripts/qa_check.mjs)
 *
 * Renders key frames of an episode:
 * - If episode.json provides `qaFrames` (e.g. 8 frames, one per Beat), renders
 *   those exact frames into a 2x4 (4 cols x 2 rows) contact sheet.
 * - Otherwise renders 6 evenly spaced frames into a 2x3 contact sheet.
 *
 * Runs automated pixel telemetry (no blank frames, no crushed pure black,
 * visible crisp ink outlines, public/ < 50 MB) and cleans up Remotion tmp dirs.
 *
 * Usage:
 *   node scripts/qa_check.mjs --episode episodes/EP001
 */

import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");

function parseArgs() {
  const args = process.argv.slice(2);
  let episodeDir = null;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--episode" && args[i + 1]) {
      episodeDir = args[++i];
    }
  }
  if (!episodeDir) {
    console.error("Usage: node scripts/qa_check.mjs --episode episodes/EP001");
    process.exit(1);
  }
  return path.resolve(REPO_ROOT, episodeDir);
}

function findChrome() {
  for (const bin of ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]) {
    if (fs.existsSync(bin)) return bin;
  }
  return null;
}

function cleanupRemotionTmp() {
  for (const entry of fs.readdirSync("/tmp")) {
    if (
      entry.startsWith("remotion-webpack-bundle-") ||
      entry.startsWith("puppeteer_dev_chrome_profile-") ||
      entry.startsWith("remotion-v4-")
    ) {
      fs.rmSync(path.join("/tmp", entry), { recursive: true, force: true });
    }
  }
}

function checkPublicSize() {
  const pubDir = path.join(REPO_ROOT, "public");
  if (!fs.existsSync(pubDir)) return 0;
  let bytes = 0;
  const walk = (dir) => {
    for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, item.name);
      if (item.isDirectory()) walk(full);
      else bytes += fs.statSync(full).size;
    }
  };
  walk(pubDir);
  const mb = bytes / (1024 * 1024);
  console.log(`[QA] public/ folder size: ${mb.toFixed(2)} MB (limit: 50 MB)`);
  if (mb > 50) {
    throw new Error(`public/ exceeds 50 MB limit (${mb.toFixed(2)} MB)!`);
  }
  return mb;
}

function main() {
  const epDir = parseArgs();
  const propsPath = path.join(epDir, "episode.json");
  if (!fs.existsSync(propsPath)) {
    throw new Error(`Missing ${propsPath}. Run python3 scripts/build_audio.py --episode ${epDir} first.`);
  }

  checkPublicSize();

  const ep = JSON.parse(fs.readFileSync(propsPath, "utf8"));
  const totalFrames = Math.max(12, ep.durationInFrames || 150);

  let frames;
  if (Array.isArray(ep.qaFrames) && ep.qaFrames.length >= 6) {
    frames = ep.qaFrames.map((f) => Math.min(totalFrames - 1, Math.max(0, Math.round(f))));
  } else {
    const ratios = [0.04, 0.2, 0.38, 0.56, 0.74, 0.92];
    frames = ratios.map((r) => Math.min(totalFrames - 1, Math.max(0, Math.round(r * (totalFrames - 1)))));
  }

  const cols = frames.length === 8 ? 4 : 3;
  const rows = Math.ceil(frames.length / cols);

  const qaFramesDir = path.join(epDir, "qa_frames");
  fs.rmSync(qaFramesDir, { recursive: true, force: true });
  fs.mkdirSync(qaFramesDir, { recursive: true });

  const chrome = findChrome();
  console.log(`[QA] Rendering ${frames.length} key frames (${frames.join(", ")}) for ${ep.episodeId} -> ${rows}x${cols} contact sheet...`);

  // Bundle once into /tmp so rendering 8 stills doesn't re-bundle webpack 8 times (5x faster!)
  const bundleDir = path.join("/tmp", `remotion-qa-bundle-${Date.now()}`);
  execFileSync("npx", ["remotion", "bundle", "src/index.ts", "--out-dir", bundleDir, "--log=error"], {
    cwd: REPO_ROOT,
    stdio: "inherit",
  });

  const stillPaths = [];
  try {
    for (let i = 0; i < frames.length; i++) {
      const f = frames[i];
      const outPng = path.join(qaFramesDir, `still_${i}_f${f}.png`);
      const cmdArgs = [
        "remotion",
        "still",
        bundleDir,
        "ShortEpisode",
        outPng,
        `--frame=${f}`,
        `--props=${propsPath}`,
        "--scale=0.5",
        "--gl=swangle",
        "--log=error",
      ];
      if (chrome) cmdArgs.push(`--browser-executable=${chrome}`);
      execFileSync("npx", cmdArgs, { cwd: REPO_ROOT, stdio: "inherit" });
      stillPaths.push(outPng);
    }
  } finally {
    fs.rmSync(bundleDir, { recursive: true, force: true });
  }

  const sheetPath = path.join(epDir, "qa_contact_sheet.png");
  const inputs = [];
  const filters = [];
  for (let i = 0; i < stillPaths.length; i++) {
    inputs.push("-i", stillPaths[i]);
    const label = `B${i + 1} F${frames[i]}`;
    filters.push(
      `[${i}:v]drawbox=x=10:y=10:w=220:h=46:color=black@0.75:t=fill,drawtext=text='${label}':x=22:y=20:fontsize=26:fontcolor=white[v${i}]`
    );
  }
  const concatInputs = stillPaths.map((_, i) => `[v${i}]`).join("");
  filters.push(`${concatInputs}concat=n=${stillPaths.length}:v=1:a=0,tile=${cols}x${rows}:padding=8:color=0x16121C[out]`);

  execFileSync(
    "ffmpeg",
    ["-y", ...inputs, "-filter_complex", filters.join(";"), "-map", "[out]", "-frames:v", "1", "-update", "1", sheetPath],
    { cwd: REPO_ROOT, stdio: "inherit" }
  );

  const pyCheck = `
import sys, json, numpy as np
from PIL import Image

paths = sys.argv[1:]
results = []
failed = False
for p in paths:
    img = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0
    luma = 0.2126*img[:,:,0] + 0.7152*img[:,:,1] + 0.0722*img[:,:,2]
    std = float(np.std(luma))
    mean = float(np.mean(luma))
    p5 = float(np.percentile(luma, 5))
    ink_ratio = float(np.mean(luma < 0.12))
    pure_black = float(np.mean(np.max(img, axis=2) < 0.01))
    ok = (std > 0.08) and (mean > 0.12) and (ink_ratio > 0.005) and (pure_black < 0.15)
    if not ok:
        failed = True
    results.append({
        "file": p.split("/")[-1],
        "meanLuma": round(mean, 3),
        "stdLuma": round(std, 3),
        "p5Luma": round(p5, 3),
        "inkRatio": round(ink_ratio, 4),
        "pureBlackShare": round(pure_black, 4),
        "status": "PASS" if ok else "FAIL"
    })
print(json.dumps(results, indent=2))
sys.exit(1 if failed else 0)
`;

  const check = spawnSync("python3", ["-c", pyCheck, ...stillPaths], {
    cwd: REPO_ROOT,
    encoding: "utf8",
  });
  console.log("[QA] Automated frame telemetry:\n" + check.stdout);
  if (check.stderr) console.error(check.stderr);

  cleanupRemotionTmp();

  if (check.status !== 0) {
    console.error(`[QA] FAILED automated frame checks! Inspect ${sheetPath}`);
    process.exit(1);
  }
  console.log(`[QA] PASS — ${rows}x${cols} contact sheet saved to ${sheetPath}`);
}

main();
