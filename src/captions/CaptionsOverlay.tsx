import React, { useMemo } from "react";
import { interpolate } from "remotion";
import type { WordTiming } from "../types";

interface CaptionsOverlayProps {
  frame: number;
  fps: number;
  words: WordTiming[];
}

interface ChunkWord {
  text: string;
  startFrame: number;
  endFrame: number;
}

interface CaptionChunk {
  words: ChunkWord[];
  startFrame: number;
  endFrame: number;
}

/**
 * Groups word timings into crisp 1-to-2-word chunks (max ~13 chars) while keeping
 * individual word boundaries intact so the currently spoken word highlights in
 * bright mustard-yellow (#FFD43B) with a subtle 1.08x spring pop.
 */
function buildCaptionChunks(words: WordTiming[], fps: number): CaptionChunk[] {
  const chunks: CaptionChunk[] = [];
  let i = 0;

  while (i < words.length) {
    const first = words[i];
    const next = words[i + 1];

    const firstStart = Math.max(0, Math.round(first.start * fps));
    const firstEnd = Math.max(firstStart + 2, Math.round(first.end * fps));

    const canPair =
      next &&
      first.word.length + 1 + next.word.length <= 13 &&
      !/[.,!?;:]$/.test(first.word) &&
      next.start - first.end < 0.2;

    if (canPair) {
      const nextStart = Math.max(firstEnd, Math.round(next.start * fps));
      const nextEnd = Math.max(nextStart + 2, Math.round(next.end * fps));
      chunks.push({
        words: [
          { text: first.word, startFrame: firstStart, endFrame: nextStart },
          { text: next.word, startFrame: nextStart, endFrame: nextEnd },
        ],
        startFrame: firstStart,
        endFrame: nextEnd,
      });
      i += 2;
    } else {
      chunks.push({
        words: [{ text: first.word, startFrame: firstStart, endFrame: firstEnd }],
        startFrame: firstStart,
        endFrame: firstEnd,
      });
      i += 1;
    }
  }

  // Eliminate 1-3 frame blink gaps between consecutive chunks
  for (let c = 0; c < chunks.length - 1; c++) {
    const gap = chunks[c + 1].startFrame - chunks[c].endFrame;
    if (gap > 0 && gap <= 4) {
      chunks[c].endFrame = chunks[c + 1].startFrame;
      chunks[c].words[chunks[c].words.length - 1].endFrame = chunks[c + 1].startFrame;
    }
  }

  return chunks;
}

/**
 * YouTube Shorts Safe-Zone Captions (Upgrade #6):
 * - Positioned strictly at 28% from bottom (clear of bottom 22% YouTube UI)
 * - Constrained horizontally inside the left 85% safe zone (clear of right 15% action buttons)
 * - 1-2 bold uppercase words with thick #0B0A0C outline
 * - Currently spoken word highlighted in bright mustard-yellow (#FFD43B) with 1.08x spring pop
 */
export const CaptionsOverlay: React.FC<CaptionsOverlayProps> = ({ frame, fps, words }) => {
  const chunks = useMemo(() => buildCaptionChunks(words, fps), [words, fps]);

  const active = chunks.find((c) => frame >= c.startFrame && frame < c.endFrame);
  if (!active) return null;

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: "28%",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        pointerEvents: "none",
        // Keep strictly clear of right 15% YouTube Shorts buttons & left edge
        paddingLeft: 80,
        paddingRight: 165,
        zIndex: 25,
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "nowrap",
          justifyContent: "center",
          alignItems: "center",
          gap: 24,
          maxWidth: 760,
        }}
      >
        {active.words.map((w, idx) => {
          const isSpoken = frame >= w.startFrame && frame < w.endFrame;
          const localF = Math.max(0, frame - w.startFrame);
          const popScale = isSpoken
            ? interpolate(localF, [0, 2, 5], [0.96, 1.08, 1.04], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })
            : 1.0;

          return (
            <span
              key={`${w.text}_${idx}`}
              style={{
                display: "inline-block",
                transform: `scale(${popScale})`,
                fontFamily: "'Montserrat', 'Arial Black', 'DejaVu Sans', sans-serif",
                fontWeight: 900,
                fontSize: 88,
                lineHeight: 1.04,
                letterSpacing: "-0.02em",
                textTransform: "uppercase",
                color: isSpoken ? "#FFD43B" : "#FFFFFF",
                WebkitTextStroke: "15px #0B0A0C",
                paintOrder: "stroke fill",
                textShadow:
                  "0px 8px 0px #0B0A0C, 0px 14px 24px rgba(11, 10, 12, 0.42)",
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};
