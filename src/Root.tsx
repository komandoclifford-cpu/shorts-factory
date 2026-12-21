import React from "react";
import { Composition } from "remotion";
import { DEFAULT_EPISODE } from "./defaultEpisode";
import { ShortScene } from "./ShortScene";
import type { EpisodeConfig } from "./types";

const ShortSceneWrapper: React.FC<Record<string, unknown>> = (props) => {
  return <ShortScene {...(props as unknown as EpisodeConfig)} />;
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
    </>
  );
};
