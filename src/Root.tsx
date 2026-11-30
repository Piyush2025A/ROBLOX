import { Composition } from "remotion";
import { VIDEO, secondsToFrames } from "./lib/video";
import { SmokeTest } from "./compositions/SmokeTest";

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
    </>
  );
};
