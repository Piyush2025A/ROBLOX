// Remotion CLI config. Video settings live in config/video.json (see src/lib/video.ts).
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(95);
Config.setPixelFormat("yuv420p");
Config.setCodec("h264");
Config.setCrf(18);
Config.setOverwriteOutput(true);

// WebGL backend. No GPU in cloud containers -> "swangle" (ANGLE on SwiftShader, CPU).
// On a GPU host set REMOTION_GL=angle (or egl/vulkan) for hardware acceleration.
Config.setChromiumOpenGlRenderer(
  (process.env.REMOTION_GL as "swangle" | "angle" | "egl" | "swiftshader" | "vulkan" | "angle-egl") ?? "swangle",
);

// Optional: reuse a preinstalled chrome-headless-shell instead of Remotion's download.
if (process.env.REMOTION_BROWSER_EXECUTABLE) {
  Config.setBrowserExecutable(process.env.REMOTION_BROWSER_EXECUTABLE);
}

const concurrency = process.env.REMOTION_CONCURRENCY;
if (concurrency) {
  Config.setConcurrency(Number.isNaN(Number(concurrency)) ? concurrency : Number(concurrency));
}
