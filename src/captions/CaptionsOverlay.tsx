import React, { useMemo } from "react";
import { interpolate } from "remotion";
import type { WordTiming } from "../types";

interface CaptionsOverlayProps {
  frame: number;
  fps: number;
  words: WordTiming[];
}

interface CaptionChunk {
  text: string;
  startFrame: number;
  endFrame: number;
}

/**
 * Groups word-level timestamps into crisp, high-retention 1-to-2-word chunks
 * (max ~12 chars) for clean centered vertical YouTube Shorts captions.
 */
function buildCaptionChunks(words: WordTiming[], fps: number): CaptionChunk[] {
  const chunks: CaptionChunk[] = [];
  let i = 0;
  while (i < words.length) {
    const first = words[i];
    const next = words[i + 1];

    const canPair =
      next &&
      first.word.length + 1 + next.word.length <= 12 &&
      !/[.,!?;:]$/.test(first.word) &&
      next.start - first.end < 0.22;

    if (canPair) {
      chunks.push({
        text: `${first.word} ${next.word}`,
        startFrame: Math.max(0, Math.round(first.start * fps)),
        endFrame: Math.max(Math.round(first.start * fps) + 2, Math.round(next.end * fps)),
      });
      i += 2;
    } else {
      chunks.push({
        text: first.word,
        startFrame: Math.max(0, Math.round(first.start * fps)),
        endFrame: Math.max(Math.round(first.start * fps) + 2, Math.round(first.end * fps)),
      });
      i += 1;
    }
  }

  // Eliminate tiny 1-2 frame flicker gaps between consecutive chunks
  for (let c = 0; c < chunks.length - 1; c++) {
    if (chunks[c + 1].startFrame - chunks[c].endFrame <= 3) {
      chunks[c].endFrame = chunks[c + 1].startFrame;
    }
  }

  return chunks;
}

export const CaptionsOverlay: React.FC<CaptionsOverlayProps> = ({ frame, fps, words }) => {
  const chunks = useMemo(() => buildCaptionChunks(words, fps), [words, fps]);

  const active = chunks.find((c) => frame >= c.startFrame && frame < c.endFrame);
  if (!active) return null;

  const localFrame = frame - active.startFrame;
  const popScale = interpolate(localFrame, [0, 2, 5], [0.9, 1.06, 1.0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: "22%",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        pointerEvents: "none",
        padding: "0 64px",
        zIndex: 20,
      }}
    >
      <div
        style={{
          transform: `scale(${popScale})`,
          fontFamily: "'Montserrat', 'Arial Black', 'DejaVu Sans', sans-serif",
          fontWeight: 900,
          fontSize: 94,
          lineHeight: 1.05,
          letterSpacing: "-0.02em",
          textTransform: "uppercase",
          textAlign: "center",
          color: "#FFFFFF",
          WebkitTextStroke: "14px #0B0A0C",
          paintOrder: "stroke fill",
          textShadow:
            "0px 8px 0px #0B0A0C, 0px 14px 28px rgba(11, 10, 12, 0.45)",
        }}
      >
        {active.text}
      </div>
    </div>
  );
};
