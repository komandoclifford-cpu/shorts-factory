#!/usr/bin/env node
/**
 * Final Episode Renderer (scripts/render_episode.mjs)
 *
 * Cloud-hardened resumable chunked renderer:
 * 1. Pre-bundles Remotion once into /tmp.
 * 2. Renders episode in resumable chunks (--chunk-size=320, --scale=0.75) with
 *    --gl=swangle --concurrency=3 --timeout=90000, skipping completed chunks.
 * 3. Concatenates chunks, Lanczos-masters cleanly to exact 1080x1920 30fps H.264
 *    (yuv420p, crf=18), muxes -14 LUFS mix.wav (AAC 192k 48kHz, +faststart),
 *    verifies streams via ffprobe, and cleans up /tmp caches.
 *
 * Usage:
 *   node scripts/render_episode.mjs --episode episodes/EP001
 *   node scripts/render_episode.mjs --episode episodes/EP001 --only-chunks=0-2
 *   node scripts/render_episode.mjs --episode episodes/EP001 --only-chunks=3-4 --finalize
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
  let chunkSize = 180;
  let scale = 0.5;
  let onlyChunks = null; // [startIdx, endIdx] inclusive
  let finalize = true;

  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--episode" && args[i + 1]) episodeDir = args[++i];
    else if (args[i] === "--out" && args[i + 1]) outName = args[++i];
    else if (args[i] === "--chunk-size" && args[i + 1]) chunkSize = Number(args[++i]);
    else if (args[i] === "--scale" && args[i + 1]) scale = Number(args[++i]);
    else if (args[i].startsWith("--only-chunks=")) {
      const parts = args[i].split("=")[1].split("-").map(Number);
      const a = parts[0];
      const b = parts.length > 1 && !Number.isNaN(parts[1]) ? parts[1] : a;
      onlyChunks = [a, b];
      finalize = false;
    } else if (args[i] === "--finalize") {
      finalize = true;
    }
  }
  if (!episodeDir) {
    console.error("Usage: node scripts/render_episode.mjs --episode episodes/EP001 [--out EP001_FINAL.mp4]");
    process.exit(1);
  }
  return { epDir: path.resolve(REPO_ROOT, episodeDir), outName, chunkSize, scale, onlyChunks, finalize };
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
      entry.startsWith("remotion-render-bundle-") ||
      entry.startsWith("puppeteer_dev_chrome_profile-") ||
      entry.startsWith("remotion-v4-")
    ) {
      fs.rmSync(path.join("/tmp", entry), { recursive: true, force: true });
    }
  }
}

function main() {
  const { epDir, outName, chunkSize, scale, onlyChunks, finalize } = parseArgs();
  const propsPath = path.join(epDir, "episode.json");
  const mixPath = path.join(epDir, "mix.wav");
  if (!fs.existsSync(propsPath)) throw new Error(`Missing ${propsPath}`);
  if (!fs.existsSync(mixPath)) throw new Error(`Missing ${mixPath}`);

  const ep = JSON.parse(fs.readFileSync(propsPath, "utf8"));
  const totalFrames = ep.durationInFrames || 150;
  const finalFilename = outName || `${ep.episodeId}_FINAL.mp4`;
  const finalMp4Path = path.join(epDir, finalFilename);
  const chunksDir = path.join(epDir, "chunks");
  fs.mkdirSync(chunksDir, { recursive: true });

  // Build chunk ranges
  const chunks = [];
  for (let start = 0; start < totalFrames; start += chunkSize) {
    const end = Math.min(totalFrames - 1, start + chunkSize - 1);
    const idx = chunks.length;
    chunks.push({
      idx,
      start,
      end,
      file: path.join(chunksDir, `chunk_${String(idx).padStart(3, "0")}.mp4`),
    });
  }

  const targetChunks = onlyChunks
    ? chunks.filter((c) => c.idx >= onlyChunks[0] && c.idx <= onlyChunks[1])
    : chunks;

  const chrome = findChrome();
  const startMs = Date.now();

  // Check if any target chunks actually need rendering
  const pending = targetChunks.filter((c) => !fs.existsSync(c.file) || fs.statSync(c.file).size < 10000);
  if (pending.length > 0) {
    const bundleDir = path.join("/tmp", `remotion-render-bundle-${Date.now()}`);
    console.log(`[RENDER] Pre-bundling Remotion once -> ${bundleDir}`);
    execFileSync("npx", ["remotion", "bundle", "src/index.ts", "--out-dir", bundleDir, "--log=error"], {
      cwd: REPO_ROOT,
      stdio: "inherit",
    });

    try {
      for (const c of pending) {
        const tmpOut = c.file + ".tmp.mp4";
        console.log(
          `[RENDER] Chunk ${c.idx + 1}/${chunks.length} (frames ${c.start}-${c.end} of ${totalFrames}, scale=${scale})...`
        );
        const renderArgs = [
          "remotion",
          "render",
          bundleDir,
          "ShortEpisode",
          tmpOut,
          `--props=${propsPath}`,
          `--frames=${c.start}-${c.end}`,
          `--scale=${scale}`,
          "--codec=h264",
          "--pixel-format=yuv420p",
          "--crf=16",
          "--gl=swangle",
          "--concurrency=2",
          "--timeout=90000",
          "--muted",
        ];
        if (chrome) renderArgs.push(`--browser-executable=${chrome}`);
        execFileSync("npx", renderArgs, { cwd: REPO_ROOT, stdio: "inherit" });
        fs.renameSync(tmpOut, c.file);
      }
    } finally {
      fs.rmSync(bundleDir, { recursive: true, force: true });
    }
  } else {
    console.log("[RENDER] All requested chunks already exist on disk.");
  }

  if (!finalize) {
    const elapsedSec = ((Date.now() - startMs) / 1000).toFixed(1);
    console.log(`[RENDER] Batch complete in ${elapsedSec}s (skipping final mux until --finalize).`);
    cleanupRemotionTmp();
    return;
  }

  // Verify all chunks exist before finalizing
  for (const c of chunks) {
    if (!fs.existsSync(c.file)) {
      throw new Error(`Cannot finalize: missing chunk ${c.file}`);
    }
  }

  const concatListPath = path.join(chunksDir, "concat.txt");
  fs.writeFileSync(
    concatListPath,
    chunks.map((c) => `file '${c.file.replace(/'/g, "'\\''")}'`).join("\n") + "\n",
    "utf8"
  );

  console.log(`[RENDER] Mastering ${chunks.length} chunks -> 1080x1920 30fps + -14 LUFS AAC -> ${finalMp4Path}`);
  const vfArgs =
    scale !== 1
      ? ["-vf", "scale=1080:1920:flags=lanczos,unsharp=3:3:0.45:3:3:0.0"]
      : [];
  execFileSync(
    "ffmpeg",
    [
      "-y",
      "-f", "concat",
      "-safe", "0",
      "-i", concatListPath,
      "-i", mixPath,
      "-map", "0:v:0",
      "-map", "1:a:0",
      ...vfArgs,
      "-c:v", "libx264",
      "-preset", "medium",
      "-crf", "18",
      "-pix_fmt", "yuv420p",
      "-r", "30",
      "-c:a", "aac",
      "-b:a", "192k",
      "-ar", "48000",
      "-shortest",
      "-movflags", "+faststart",
      finalMp4Path,
    ],
    { cwd: REPO_ROOT, stdio: "inherit" }
  );

  fs.rmSync(chunksDir, { recursive: true, force: true });
  cleanupRemotionTmp();

  const elapsedSec = ((Date.now() - startMs) / 1000).toFixed(1);
  const sizeMb = (fs.statSync(finalMp4Path).size / (1024 * 1024)).toFixed(2);
  console.log(`[RENDER] Done in ${elapsedSec}s -> ${finalMp4Path} (${sizeMb} MB)`);

  const probe = execFileSync(
    "ffprobe",
    [
      "-v", "error",
      "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels",
      "-of", "json",
      finalMp4Path,
    ],
    { encoding: "utf8" }
  );
  console.log("[RENDER] ffprobe verification:\n" + probe);
}

main();
