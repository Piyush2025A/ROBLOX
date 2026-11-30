import { Composition } from "remotion";
import { VIDEO, secondsToFrames } from "./lib/video";
import { SmokeTest } from "./compositions/SmokeTest";
import { CharacterPreview } from "./compositions/CharacterPreview";
import { StoryVideo, type ScenesJ, type Timeline } from "./engine/Story";
import timeline001 from "../stories/001-the-night-mailman/timeline.json";
import scenes001 from "../stories/001-the-night-mailman/scenes.json";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="SmokeTest"
        component={SmokeTest}
        durationInFrames={secondsToFrames(2)}
        fps={VIDEO.fps}
        width={VIDEO.width}
        height={VIDEO.height}
        defaultProps={{ glbUrl: "smoke/smoke_character.glb", caption: "SMOKE TEST OK" }}
      />
      {/* Benchmark: same scene, 10 s (240 frames) for throughput measurement. */}
      <Composition
        id="Benchmark"
        component={SmokeTest}
        durationInFrames={secondsToFrames(10)}
        fps={VIDEO.fps}
        width={VIDEO.width}
        height={VIDEO.height}
        defaultProps={{ glbUrl: "smoke/smoke_character.glb", caption: "BENCHMARK" }}
      />
      {/* Story 001, first 6 shots (frames 0-153 of the storyboard timeline). */}
      <Composition id="Story001Opening" component={StoryVideo} durationInFrames={(scenes001 as unknown as ScenesJ).durationInFrames} fps={VIDEO.fps}
        width={VIDEO.width} height={VIDEO.height}
        defaultProps={{ timeline: timeline001 as unknown as Timeline, scenes: scenes001 as unknown as ScenesJ }} />
      {/* Character design-sheet stills (360x640, real engine). */}
      <Composition
        id="CharacterPreview"
        component={CharacterPreview}
        durationInFrames={1}
        fps={VIDEO.fps}
        width={VIDEO.width}
        height={VIDEO.height}
        defaultProps={{ asset: "beagle", view: 0, framing: "full" as const, expression: "neutral", lighting: "studio" as const, attach: "none" as const }}
      />
    </>
  );
};
