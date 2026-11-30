# CLAUDE.md: Roblox Shorts pipeline

## Objective
Build a reusable, automated system that produces high-quality **Roblox-style animated YouTube Shorts**,
inspired by the style of https://www.youtube.com/@Gneef/shorts. Use that channel as a style reference only:
create original stories, characters and assets. Never copy its videos, characters or audio.

## Mandatory video settings (do not change without explicit approval)
| Setting | Value |
|---|---|
| Resolution | **360 × 640** |
| Frame rate | **24 FPS** |
| Aspect ratio | **9:16** |

The single source of truth is `config/video.json`. TypeScript reads it through `src/lib/video.ts` (`VIDEO`, `secondsToFrames`),
and Python reads it through `pipeline/video_config.py`. Never hardcode width, height or fps anywhere else.
`python -m pipeline.probe <file.mp4>` validates any output against the spec.

## Technology stack
| Layer | Tool | Location |
|---|---|---|
| 3D assets, characters, environments, rigging, GLB export | Headless **Blender 4.5 LTS** (`blender -b --factory-startup --python …`) | `blender/scripts/` |
| Animation, lighting, shadows, cameras, 3D rendering | **Three.js** via **React Three Fiber** | `src/` |
| Frame sync, captions, composition, video render | **Remotion** (`@remotion/three` `ThreeCanvas`) | `src/compositions/`, `src/Root.tsx` |
| Audio processing, mixing, loudness, encoding | **FFmpeg** | `pipeline/audio.py` |
| Automation, reference-video analysis | **Python** (`.venv`) | `pipeline/` |
| Voice + SFX generation | **ElevenLabs** (connector; `ELEVENLABS_API_KEY` in `.env` for scripts) | `pipeline/voice.py` (pace + alignment) |
| Sound design + mix | Cue sheets + procedural layers + FFmpeg | `stories/<id>/audio/*.json`, `pipeline/mix.py`, `pipeline/sfx_synth.py`, `docs/audio.md` |

Data flow: Blender produces `.glb` files in `public/…`, which Remotion/R3F loads (`useGlb` uses `delayRender`, so frames are deterministic).
Remotion renders a silent h264 file, then FFmpeg applies loudnorm, mixes the audio and muxes the final `.mp4` into `output/`.

## Commands
```bash
bash setup.sh                 # reproducible, idempotent setup (apt, Blender, .venv, npm, headless Chromium)
bash scripts/smoke_test.sh    # end-to-end check across Blender, Remotion/WebGL, FFmpeg and spec validation
bash scripts/benchmark.sh     # render throughput + GPU detection (writes to output/bench/)
bash scripts/versions.sh      # print installed versions
npm run studio                # Remotion Studio (interactive preview)
```

## Rendering environment notes
- Cloud containers have **no GPU**. WebGL runs on CPU through `--gl=swangle` (ANGLE + SwiftShader), which is the default in `remotion.config.ts`.
  `angle` and `swiftshader` fail without a GPU. On a GPU host, set `REMOTION_GL=angle` (or `egl`/`vulkan`) and re-benchmark.
- CPU baseline on 4 vCPU is about 14 fps (about 0.6× realtime), so a 60 s Short (1,440 frames) takes roughly 1.7 min to render. See `docs/benchmark-cpu-baseline.md`.
- Beyond 2–4 concurrent tabs, rendering is CPU-bound. Set `REMOTION_CONCURRENCY` in `.env`.
- Every animation must derive from `useCurrentFrame()`. Never use `useFrame`, clocks or `Math.random()` without a seed, because they break determinism.

## Conventions
- Keep it modular. Blender scripts take CLI args after `--` and write to paths passed in. Compositions take props. Python helpers are importable modules.
- Never commit secrets (`.env` is gitignored, and `.env.example` documents the keys).
- Never commit generated or large media: `output/`, `public/smoke/` and `*.mp4/*.wav/*.mp3` are gitignored. Small source assets may go in `assets/`.
- Pin dependency versions (`package.json`, `pipeline/requirements.txt`, and `BLENDER_VERSION`/`BLENDER_SHA256` in `setup.sh`).

## Status
- Setup phase complete.
- Reference analysis complete (30/30 videos; 253,034 frames computed; 4,748 frames visually inspected). See `docs/reference/README.md`, `docs/reference/metrics.md`, `docs/reference/per-video.md` and **`docs/style-bible.md`** (the style bible to follow).
- Reference footage, frames and any reference imagery stay in `reference/` (gitignored). Never commit them, and never copy reference stories, characters, names or audio.
- Story 001 "The Night Mailman" is scripted and storyboarded in `stories/001-the-night-mailman/` (awaiting approval). Edit `story.json`, then rebuild the storyboard with `python -m pipeline.story.build_storyboard stories/<id>` (add `--alignment words.json` once a voice track exists).
- Characters for story 001's first 6 s are built (awaiting approval): `docs/characters/README.md`. Rebuild with `bash scripts/build_characters.sh`; validate with `python -m pipeline.assets.validate`.
- Environments and props for the first 6 s are built, with test frames for shots 1–6 (awaiting approval): `docs/environments/README.md`, `docs/shots/`. Rebuild with `bash scripts/build_environments.sh`. The composition is `Story001Opening`.
- The first 6 s are animated (144 frames, `Story001Opening`, awaiting approval). Animation is data-driven from `stories/<id>/scenes.json`; see `docs/engine.md`.
- The first 6 s have final voice, SFX, ambience and music (awaiting approval): `docs/audio.md`. Voice is ElevenLabs `eleven_v4` "Grandpa Storyteller Oxley", tightened and stretched 1.3× by `pipeline.voice` to 238 wpm. Cuts, captions and keyed motion follow the real word timestamps through word anchors (`"@midnight"`) in `scenes.json` (`docs/engine.md`). Mix with `python -m pipeline.mix stories/001-the-night-mailman/audio/opening_mix.json --video <silent.mp4> --out <final.mp4>`.
- ElevenLabs is on the **free plan** (per-minute generation limit; free-plan audio is licensed non-commercial with attribution, so regenerate on a paid plan before publishing). Epidemic Sound downloads are refused on this account.
- **Not started, and each needs approval:** the remaining 54 s (environments, characters, shots, voice sections, mix).
