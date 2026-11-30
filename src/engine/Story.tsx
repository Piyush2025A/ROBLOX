import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { Grade, WordCaption } from "../scenes/Caption";
import { ShotView, type ShotJ } from "./Shot";

export type Timeline = {
  shots: { index: number; start_f: number; end_f: number }[];
  words: { w: string; s: number; e: number }[];
};
export type ScenesJ = { story: string; durationInFrames: number; shots: ShotJ[] };

/**
 * Generic story renderer: shot boundaries + caption words come from the storyboard timeline, everything
 * visual comes from the scene JSON (one entry per storyboard shot, in order). Hard cuts at shot boundaries.
 */
export const StoryVideo: React.FC<{ timeline: Timeline; scenes: ScenesJ }> = ({ timeline, scenes }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const shots = timeline.shots.slice(0, scenes.shots.length);
  let i = shots.findIndex((s) => frame >= s.start_f && frame <= s.end_f);
  if (i < 0) i = shots.length - 1;
  const s = shots[i];
  const shot = scenes.shots[i];
  const t = frame / fps;
  // latest word that has started (short hold after its end so captions never blink off between words)
  let word: string | null = null;
  for (const w of timeline.words) {
    if (w.s > t) break;
    if (t < w.e + 0.12) word = w.w;
  }
  return (
    <AbsoluteFill style={{ backgroundColor: "#0a0d18" }}>
      <ShotView key={shot.id} shot={shot} f={frame - s.start_f} />
      <Grade {...(shot.grade ?? {})} />
      <WordCaption word={word} />
    </AbsoluteFill>
  );
};
