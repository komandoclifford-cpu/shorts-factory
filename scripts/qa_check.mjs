#!/usr/bin/env node
/**
 * Automated Visual QA Script (scripts/qa_check.mjs)
 *
 * Before any full render, renders 6 evenly spaced key still frames of an episode,
 * stitches them into a 2x3 contact sheet via ffmpeg, runs automated pixel checks
 * (no blank frames, no crushed pure-black frames, visible ink outlines), and
 * cleans up temporary Remotion caches.
 *
 * Usage:
 *   node scripts/qa_check.mjs --episode episodes/EP000_TEST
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
    console.error("Usage: node scripts/qa_check.mjs --episode episodes/EP000_TEST");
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

  // Pick 6 key frames spanning start -> early -> mid-early -> mid-late -> late -> finale
  const ratios = [0.04, 0.2, 0.38, 0.56, 0.74, 0.92];
  const frames = ratios.map((r) => Math.min(totalFrames - 1, Math.max(0, Math.round(r * (totalFrames - 1)))));

  const qaFramesDir = path.join(epDir, "qa_frames");
  fs.mkdirSync(qaFramesDir, { recursive: true });

  const chrome = findChrome();
  console.log(`[QA] Rendering 6 key frames (${frames.join(", ")}) for ${ep.episodeId}...`);

  const stillPaths = [];
  for (let i = 0; i < frames.length; i++) {
    const f = frames[i];
    const outPng = path.join(qaFramesDir, `still_${i}_f${f}.png`);
    const cmdArgs = [
      "remotion",
      "still",
      "src/index.ts",
      "ShortEpisode",
      outPng,
      `--frame=${f}`,
      `--props=${propsPath}`,
      "--scale=0.5",
      "--gl=swangle",
      "--log=error",
    ];
    if (chrome) {
      cmdArgs.push(`--browser-executable=${chrome}`);
    }
    execFileSync("npx", cmdArgs, { cwd: REPO_ROOT, stdio: "inherit" });
    stillPaths.push(outPng);
  }

  // Stitch into a labeled 3x2 (2 rows x 3 cols) contact sheet via ffmpeg
  const sheetPath = path.join(epDir, "qa_contact_sheet.png");
  const inputs = [];
  const filters = [];
  for (let i = 0; i < stillPaths.length; i++) {
    inputs.push("-i", stillPaths[i]);
    filters.push(
      `[${i}:v]drawbox=x=12:y=12:w=180:h=46:color=black@0.72:t=fill,drawtext=text='F${frames[i]}':x=26:y=22:fontsize=28:fontcolor=white[v${i}]`
    );
  }
  const concatInputs = stillPaths.map((_, i) => `[v${i}]`).join("");
  filters.push(`${concatInputs}concat=n=6:v=1:a=0,tile=3x2:padding=8:color=0x16121C[out]`);

  execFileSync(
    "ffmpeg",
    ["-y", ...inputs, "-filter_complex", filters.join(";"), "-map", "[out]", "-frames:v", "1", "-update", "1", sheetPath],
    { cwd: REPO_ROOT, stdio: "inherit" }
  );

  // Automated pixel inspection on the 6 frames via Python + Pillow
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
    ok = (std > 0.08) and (mean > 0.15) and (ink_ratio > 0.005) and (pure_black < 0.15)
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
  console.log(`[QA] PASS — Contact sheet saved to ${sheetPath}`);
}

main();
