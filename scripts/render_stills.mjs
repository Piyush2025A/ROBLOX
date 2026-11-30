// Batch-render CharacterPreview stills with the real engine (Remotion + R3F + Three.js, headless Chromium).
// node scripts/render_stills.mjs <jobs.json> <outDir>   jobs: [{ "id": "...", "props": {...} }]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const [jobsPath, outDir] = process.argv.slice(2);
const jobs = JSON.parse(fs.readFileSync(jobsPath, "utf8"));
fs.mkdirSync(outDir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public") });
const gl = process.env.REMOTION_GL ?? "swangle";
const browserExecutable = process.env.REMOTION_BROWSER_EXECUTABLE || null;
const t0 = Date.now();
let done = 0;
const queue = [...jobs];
const worker = async () => {
  while (queue.length) {
    const job = queue.shift();
    const out = path.join(outDir, `${job.id}.png`);
    if (fs.existsSync(out) && !process.env.FORCE) { done++; continue; }
    const composition = await selectComposition({ serveUrl, id: job.composition ?? "CharacterPreview", inputProps: job.props ?? {},
      chromiumOptions: { gl }, browserExecutable });
    await renderStill({ composition, serveUrl, output: out, inputProps: job.props ?? {}, imageFormat: "png", frame: job.frame ?? 0,
      chromiumOptions: { gl }, browserExecutable, timeoutInMilliseconds: 120000,
      onBrowserLog: process.env.DEBUG ? (l) => console.log('[browser]', l.text) : undefined });
    done++;
    if (done % 10 === 0) console.log(`${done}/${jobs.length}`);
  }
};
await Promise.all(Array.from({ length: Number(process.env.PAR ?? 2) }, worker));
console.log(`STILLS_OK ${jobs.length} in ${((Date.now() - t0) / 1000).toFixed(1)}s -> ${outDir}`);
