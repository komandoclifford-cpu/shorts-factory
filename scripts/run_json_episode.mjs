#!/usr/bin/env node
/**
 * Reusable JSON Episode Runner (scripts/run_json_episode.mjs)
 *
 * Reads episodes/EP###/episode.json containing:
 *   { script, title, description, pinnedComment, beats: [...] }
 * Generates TTS audio + -14 LUFS mix (with 0.35s pre-pivot music duck),
 * updates episodes/EP###/episode.json with word timestamps & beat frames,
 * renders the 1080x1920 30fps MP4 via the JsonEpisode composition, writes
 * EP###_POST_THIS.txt, and uploads both deliverables to Google Drive
 * folder YT_SHORTS_READY.
 *
 * Usage:
 *   node scripts/run_json_episode.mjs EP002
 *   node scripts/run_json_episode.mjs EP002 --skip-upload
 */

import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");
const DRIVE_FOLDER_ID = "1a95WhkprmqwmkeLHxjgrM1b13kM1VQSw";
const FPS = 30;

function parseArgs() {
  const args = process.argv.slice(2);
  let target = null;
  let skipUpload = false;
  let reuseVoice = false;
  for (const a of args) {
    if (a === "--skip-upload") skipUpload = true;
    else if (a === "--reuse-voice") reuseVoice = true;
    else if (!a.startsWith("--")) target = a;
  }
  if (!target) {
    console.error("Usage: node scripts/run_json_episode.mjs EP### [--skip-upload] [--reuse-voice]");
    process.exit(1);
  }
  const epId = path.basename(target);
  const epDir = target.includes("/") ? path.resolve(REPO_ROOT, target) : path.join(REPO_ROOT, "episodes", epId);
  return { epId, epDir, skipUpload, reuseVoice };
}

function findChrome() {
  for (const bin of ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]) {
    if (fs.existsSync(bin)) return bin;
  }
  return null;
}

function cleanupTmp() {
  for (const entry of fs.readdirSync("/tmp")) {
    if (
      entry.startsWith("remotion-webpack-bundle-") ||
      entry.startsWith("remotion-json-bundle-") ||
      entry.startsWith("puppeteer_dev_chrome_profile-") ||
      entry.startsWith("remotion-v4-")
    ) {
      fs.rmSync(path.join("/tmp", entry), { recursive: true, force: true });
    }
  }
}

function normalizeSfxList(sfx) {
  if (!sfx) return [];
  const items = Array.isArray(sfx) ? sfx : [sfx];
  const allowed = new Set(["whoosh", "pop", "cash", "chime", "paper", "stamp", "impact", "riser"]);
  return items
    .map((s) => String(s).trim().toLowerCase())
    .filter((s) => allowed.has(s));
}

function main() {
  const { epId, epDir, skipUpload, reuseVoice } = parseArgs();
  const epJsonPath = path.join(epDir, "episode.json");
  if (!fs.existsSync(epJsonPath)) {
    throw new Error(`Missing ${epJsonPath}`);
  }

  const raw = JSON.parse(fs.readFileSync(epJsonPath, "utf8"));
  const beats = Array.isArray(raw.beats) ? raw.beats : [];
  if (beats.length === 0) {
    throw new Error(`${epJsonPath} must define a non-empty "beats" array.`);
  }

  const scriptText = (raw.script || beats.map((b) => b.beatText || "").join(" ")).trim();
  if (!scriptText) {
    throw new Error(`${epJsonPath} must define "script" or beatText values.`);
  }

  // Build preliminary script.json for build_audio.py
  const scriptJsonPath = path.join(epDir, "script.json");
  const scriptPayload = {
    episodeId: raw.episodeId || epId,
    title: raw.title || epId,
    text: scriptText,
    voice: raw.voice || "en-US-AndrewMultilingualNeural",
    ttsRate: raw.ttsRate || "+18%",
    ttsPitch: raw.ttsPitch || "+3Hz",
    voiceTempo: raw.voiceTempo || 1.05,
    maxPauseSeconds: 0.12,
    tailSeconds: 0.25,
    musicPivotTime: -1,
    sfxCues: [],
  };
  fs.writeFileSync(scriptJsonPath, JSON.stringify(scriptPayload, null, 2), "utf8");

  // Pass 1: synthesize voice & word timings
  const audioArgs = ["scripts/build_audio.py", "--episode", epDir];
  if (reuseVoice) audioArgs.push("--reuse-voice");
  execFileSync("python3", audioArgs, { cwd: REPO_ROOT, stdio: "inherit" });

  // Read generated words & compute exact per-beat startFrame/endFrame + pivot time + SFX
  const generated = JSON.parse(fs.readFileSync(epJsonPath, "utf8"));
  const words = generated.words || [];
  const totalFrames = generated.durationInFrames || 150;

  // Map each beat proportionally by word count onto trimmed word timestamps
  let cursor = 0;
  const timedBeats = beats.map((b, idx) => {
    const wc = (b.beatText || "").trim().split(/\s+/).filter(Boolean).length || 1;
    const startWord = words[Math.min(words.length - 1, cursor)] || { start: 0 };
    const endIdx = idx === beats.length - 1 ? words.length - 1 : Math.min(words.length - 1, cursor + wc - 1);
    const endWord = words[endIdx] || { end: totalFrames / FPS };
    cursor += wc;
    const startFrame = idx === 0 ? 0 : Math.max(0, Math.round((startWord.start || 0) * FPS));
    const endFrame = idx === beats.length - 1 ? totalFrames : Math.max(startFrame + 18, Math.round((endWord.end || 0) * FPS));
    return { ...b, startFrame, endFrame };
  });

  // Detect "You see" or first nightBlue beat for 0.35s pre-pivot music duck & mood shift
  let pivotTime = -1;
  for (const b of timedBeats) {
    if (/you see/i.test(b.beatText || "") || b.lighting === "nightBlue") {
      pivotTime = Math.max(0.4, b.startFrame / FPS);
      break;
    }
  }

  const sfxCues = [];
  timedBeats.forEach((b, idx) => {
    if (idx > 0) {
      sfxCues.push({ time: Number(Math.max(0, b.startFrame / FPS - 0.08).toFixed(3)), type: "whoosh", gainDb: -8.5 });
    }
    for (const sfxType of normalizeSfxList(b.sfx)) {
      sfxCues.push({ time: Number(Math.max(0, b.startFrame / FPS + 0.05).toFixed(3)), type: sfxType, gainDb: -7.0 });
    }
  });

  // Pass 2: re-mix SFX + 0.35s pre-pivot music duck reusing cached voice
  scriptPayload.musicPivotTime = pivotTime;
  scriptPayload.sfxCues = sfxCues;
  fs.writeFileSync(scriptJsonPath, JSON.stringify(scriptPayload, null, 2), "utf8");
  execFileSync("python3", ["scripts/build_audio.py", "--episode", epDir, "--reuse-voice"], {
    cwd: REPO_ROOT,
    stdio: "inherit",
  });

  // Reload refreshed audio metadata and write final JsonEpisode payload
  const refreshed = JSON.parse(fs.readFileSync(epJsonPath, "utf8"));
  const finalEpisodeJson = {
    episodeId: raw.episodeId || epId,
    title: raw.title || epId,
    description: raw.description || "",
    pinnedComment: raw.pinnedComment || "",
    script: scriptText,
    fps: FPS,
    durationInFrames: refreshed.durationInFrames,
    audioSrc: refreshed.audioSrc,
    words: refreshed.words,
    mouthEnvelope: refreshed.mouthEnvelope,
    beats: timedBeats,
  };
  fs.writeFileSync(epJsonPath, JSON.stringify(finalEpisodeJson, null, 2), "utf8");

  // Write EP###_POST_THIS.txt
  const postTxtPath = path.join(epDir, `${epId}_POST_THIS.txt`);
  const postBody = [
    "TITLE:",
    raw.title || epId,
    "",
    "DESCRIPTION:",
    raw.description || "",
    "",
    "PINNED COMMENT:",
    raw.pinnedComment || "",
    "",
  ].join("\n");
  fs.writeFileSync(postTxtPath, postBody, "utf8");

  // Render final 1080x1920 30fps MP4 via JsonEpisode composition
  const bundleDir = path.join("/tmp", `remotion-json-bundle-${Date.now()}`);
  const rawVideoPath = path.join(epDir, "_json_video_only.mp4");
  const finalMp4Path = path.join(epDir, `${epId}_FINAL.mp4`);
  const mixPath = path.join(epDir, "mix.wav");
  const chrome = findChrome();

  try {
    execFileSync("npx", ["remotion", "bundle", "src/index.ts", "--out-dir", bundleDir, "--log=error"], {
      cwd: REPO_ROOT,
      stdio: "inherit",
    });

    const renderArgs = [
      "remotion",
      "render",
      bundleDir,
      "JsonEpisode",
      rawVideoPath,
      `--props=${epJsonPath}`,
      "--codec=h264",
      "--pixel-format=yuv420p",
      "--crf=18",
      "--gl=swangle",
      "--concurrency=2",
      "--timeout=90000",
      "--muted",
    ];
    if (chrome) renderArgs.push(`--browser-executable=${chrome}`);
    execFileSync("npx", renderArgs, { cwd: REPO_ROOT, stdio: "inherit" });
  } finally {
    fs.rmSync(bundleDir, { recursive: true, force: true });
  }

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
  cleanupTmp();

  if (!skipUpload) {
    execFileSync("bash", ["scripts/upload_gdrive.sh", finalMp4Path, postTxtPath, DRIVE_FOLDER_ID], {
      cwd: REPO_ROOT,
      stdio: "inherit",
    });
  }

  console.log(`[JSON-RUNNER] Complete -> ${finalMp4Path}`);
}

main();
