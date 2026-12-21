import React from "react";
import { Composition } from "remotion";
import { DEFAULT_EPISODE } from "./defaultEpisode";
import { DEFAULT_JSON_EPISODE, JsonEpisode, type JsonEpisodeConfig } from "./JsonEpisode";
import { ShortScene } from "./ShortScene";
import type { EpisodeConfig } from "./types";

const ShortSceneWrapper: React.FC<Record<string, unknown>> = (props) => {
  return <ShortScene {...(props as unknown as EpisodeConfig)} />;
};

const JsonEpisodeWrapper: React.FC<Record<string, unknown>> = (props) => {
  return <JsonEpisode {...(props as unknown as JsonEpisodeConfig)} />;
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="ShortEpisode"
        component={ShortSceneWrapper}
        durationInFrames={DEFAULT_EPISODE.durationInFrames}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_EPISODE as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) => {
          const ep = props as unknown as EpisodeConfig;
          return {
            durationInFrames: ep.durationInFrames || 150,
            fps: ep.fps || 30,
            width: 1080,
            height: 1920,
          };
        }}
      />
      <Composition
        id="JsonEpisode"
        component={JsonEpisodeWrapper}
        durationInFrames={DEFAULT_JSON_EPISODE.durationInFrames}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_JSON_EPISODE as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) => {
          const ep = props as unknown as JsonEpisodeConfig;
          return {
            durationInFrames: ep.durationInFrames || 150,
            fps: ep.fps || 30,
            width: 1080,
            height: 1920,
          };
        }}
      />
    </>
  );
};
