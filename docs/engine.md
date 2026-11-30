# Data-driven animation engine

A video is **data**, not code:
- `stories/<id>/timeline.json` (from `build_storyboard.py`) holds shot boundaries and word timings, which drive cuts and captions.
- `stories/<id>/scenes.json` holds one entry per storyboard shot: set, lighting, camera, actors, effects.

The generic renderer is `src/engine/Story.tsx` (`StoryVideo`) plus `Shot.tsx`. New videos only need new JSON, plus new assets registered in `src/engine/registry.ts`.

## Tracks (`src/engine/interp.ts`)
Any value can be a constant or a keyframe track. Frame numbers are local to the shot, at 24 fps:
```json
{ "k": [[0, [7, 2.6, 23]], [24, [6.6, 2.7, 21.9]]], "ease": "inOut" }
```
- Easing is `inOut` (default), `linear`, `in`, `out` or `hold`.
- Strings always step from one value to the next, e.g. expressions: `{ "k": [[0, "scared"], [8, "wide"]] }`.

### Word anchors (`src/engine/anchors.ts`)
A key time can be a string, resolved per shot against the real voice timestamps in `timeline.json`, so
re-recording the voice re-times every movement without editing the scene JSON:

| key | means |
|---|---|
| `"@midnight"` | shot-local frame where that word (of this shot's narration) starts |
| `"@stops+2"`, `"@stops-1"` | the same, plus or minus frames |
| `"@stops.e"` | where the word ends |
| `"end"`, `"end-3"` | last frame of the shot |
| `"50%"` | fraction of the shot |

```json
"expression": { "k": [[0, "scared"], ["@midnight", "wide"]] },
"camera": { "pos": { "k": [[0, [7, 2.6, 23]], ["end", [6.6, 2.7, 21.9]]] } }
```
`reveal.start` accepts the same strings. An anchor naming a word that is not in the shot throws at render time.
`narrationCut` (top level, seconds) stops captions where a cut of the story stops the voice.

## Shot entry
| key | meaning |
|---|---|
| `set` | `{type, ...params}`. Types: `maple_street` (night, seed, deadLampAt, drivewayAt, noLamps, clear, litIntensity, allLitWithDogs, reveal {start, step}), `wall_window`, `bedroom_kid`, `ground` |
| `planes`, `props` | extra textured ground planes and static GLB props (with optional `contactShadow`) |
| `env` | `hemi` [sky, ground, intensity], `dir` (sun or moon, with an optional `shadow` box), `fog`, `background`, `bloom` {strength, radius, threshold}, `exposure` |
| `grade` | compositing vignette and colour wash |
| `lights` | `spot` / `point` lights with tracked `pos`, `target` and `intensity` |
| `camera` | tracked `pos`, `target` and `fov`, plus optional `shake` {amp, freq} (seeded noise) |
| `actors` | see below |
| `fx` | `moths` (orbit a tracked centre), `fog` (drifting banks), `dust` (motes in a box) |

## Actors
| type | fields |
|---|---|
| `character` | `asset`, `layers`, `expression`, `glow`, `groundSnap` (default true) |
| `mailman_pram` | `layers`, `glow`, `wheel`. The pram is placed between the hands every frame. |
| `human_carrier` | `asset` (human), `layers`, `expression`. The carrier hangs from the hands. |
| `carrier_baby_puppy` | `puppyLayers`, `puppyExpression`, `babyExpression`, `puppyPos`, `puppyRot` |
| `prop` | `asset` |

All actors also take: `position` and `rotation` (tracks; rotation can be a yaw number), `scale`, `contactShadow` {size, opacity, offset} (a soft AO blob) and `tremble` {amp, freq}.

**Layers** combine the clips baked into the GLBs: `{ "clip": "walk", "speed": 0.85, "offset": 0, "bones": ["Leg.L", "Leg.R", "Root"], "loop": true }`.
- Clip time = offset + seconds × speed.
- `bones` masks the layer to those bones.
- Later layers override earlier ones on the bones they own (e.g. walking legs plus carry arms).
- `loop: false` holds the last pose.

## Determinism
- No clocks and no `Math.random`.
- Noise and particle layouts are seeded.
- The renderer holds each Remotion capture until all GLBs and textures have loaded.
- GLBs are cached per page, so cuts don't reload them.

## Render
```bash
npx remotion render src/index.ts Story001Opening output/video/story001_opening_6s_silent.mp4 --concurrency=2
```
```bash
.venv/bin/python -m pipeline.mix stories/001-the-night-mailman/audio/opening_mix.json --video output/video/story001_opening_6s_silent.mp4 --out output/video/story001_opening_6s.mp4
```
```bash
.venv/bin/python -m pipeline.probe output/video/story001_opening_6s.mp4
```
Voice and sound: see [audio.md](audio.md).
