import video from "../../config/video.json";

/** Mandatory output settings (360x640 @ 24fps, 9:16). Import these; never hardcode. */
export const VIDEO = {
  width: video.width,
  height: video.height,
  fps: video.fps,
} as const;

export const secondsToFrames = (s: number) => Math.round(s * VIDEO.fps);
