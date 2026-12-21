#!/usr/bin/env node
/**
 * Final Episode Renderer (scripts/render_episode.mjs)
 *
 * Renders 1080x1920 30fps H.264 MP4 with --gl=swangle, muxes the -14 LUFS mix.wav
 * cleanly via ffmpeg (-map 0:v:0 -map 1:a:0), verifies streams with ffprobe, and
 * cleans up all Remotion temp directories.
 *
 * Usage:
 *   node scripts/render_episode.mjs --episode episodes/EP000_TEST [--out EP000_TEST.mp4]
 */

import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");

function parseArgs() {
  const args = process.argv.slice(2);
  let episodeDir = null;
  let outName = null;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--episode" && args[i + 1]) episodeDir = args[++i];
    else if (args[i] === "--out" && args[i + 1]) outName = args[++i];
  }
  if (!episodeDir) {
    console.error("Usage: node scripts/render_episode.mjs --episode episodes/EP000_TEST [--out EP000_TEST.mp4]");
    process.exit(1);
  }
  return { epDir: path.resolve(REPO_ROOT, episodeDir), outName };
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

function main() {
  const { epDir, outName } = parseArgs();
  const propsPath = path.join(epDir, "episode.json");
  const mixPath = path.join(epDir, "mix.wav");
  if (!fs.existsSync(propsPath)) throw new Error(`Missing ${propsPath}`);
  if (!fs.existsSync(mixPath)) throw new Error(`Missing ${mixPath}`);

  const ep = JSON.parse(fs.readFileSync(propsPath, "utf8"));
  const finalFilename = outName || `${ep.episodeId}_FINAL.mp4`;
  const rawVideoPath = path.join(epDir, "_video_only.mp4");
  const finalMp4Path = path.join(epDir, finalFilename);

  const chrome = findChrome();
  const startMs = Date.now();
  console.log(`[RENDER] Starting 1080x1920 30fps render for ${ep.episodeId} (${ep.durationInFrames} frames)...`);

  const renderArgs = [
    "remotion",
    "render",
    "src/index.ts",
    "ShortEpisode",
    rawVideoPath,
    `--props=${propsPath}`,
    "--codec=h264",
    "--pixel-format=yuv420p",
    "--crf=18",
    "--gl=swangle",
    "--concurrency=1",
    "--timeout=90000",
    "--muted",
  ];
  if (chrome) renderArgs.push(`--browser-executable=${chrome}`);

  execFileSync("npx", renderArgs, { cwd: REPO_ROOT, stdio: "inherit" });

  // Mux rendered video with -14 LUFS stereo mix.wav (replaces any silent Remotion audio track)
  console.log(`[RENDER] Muxing video + -14 LUFS audio -> ${finalMp4Path}`);
  execFileSync(
    "ffmpeg",
    [
      "-y",
      "-i", rawVideoPath,
      "-i", mixPath,
      "-map", "0:v:0",
      "-map", "1:a:0",
      "-c:v", "copy",
      "-c:a", "aac",
      "-b:a", "192k",
      "-ar", "48000",
      "-shortest",
      "-movflags", "+faststart",
      finalMp4Path,
    ],
    { cwd: REPO_ROOT, stdio: "inherit" }
  );

  fs.rmSync(rawVideoPath, { force: true });
  cleanupRemotionTmp();

  const elapsedSec = ((Date.now() - startMs) / 1000).toFixed(1);
  const sizeMb = (fs.statSync(finalMp4Path).size / (1024 * 1024)).toFixed(2);
  console.log(`[RENDER] Done in ${elapsedSec}s -> ${finalMp4Path} (${sizeMb} MB)`);

  // Verify output via ffprobe
  const probe = execFileSync(
    "ffprobe",
    [
      "-v", "error",
      "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
      "-of", "json",
      finalMp4Path,
    ],
    { encoding: "utf8" }
  );
  console.log("[RENDER] ffprobe verification:\n" + probe);
}

main();
