import { Composition } from "remotion";
import { VIDEO, secondsToFrames } from "./lib/video";
import { SmokeTest } from "./compositions/SmokeTest";
import { CharacterPreview } from "./compositions/CharacterPreview";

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
