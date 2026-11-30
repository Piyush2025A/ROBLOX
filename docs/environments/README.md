# Environments and props: story 001, first 6 seconds

Test frames: [../shots/story001_opening_testframes.jpg](../shots/story001_opening_testframes.jpg). These are single 360×640 frames rendered by the real pipeline: Remotion + React Three Fiber + Three.js on CPU WebGL, at the storyboard frame numbers (24 fps timeline). No animation video has been rendered yet.

| Shot | Frame | Set | Characters and props |
|---|---|---|---|
| 1 (0:00–1:04) | 12 | Maple Street at midnight: houses with a few warm windows, picket fences, dead street lamp, fog banks, moths | Mailman + pram (hands on the handle via attach points), globe glow with a flicker cue on "stops" |
| 2 (1:04–1:58) | 31 | Close-up wall with a real window opening, deep interior sill, dark room, curtains | Beagle sitting on the sill (ground-snapped to the sill top), scared face, the Mailman's beam sliding across |
| 3 (1:58–2:17) | 45 | Kid's bedroom at dawn: open sash, blown curtains, bed with the quilt thrown back, dino poster, rug, blocks; lawn with pram tracks one storey below | — |
| 4 (2:17–3:67) | 70 | Same street by day: the family's house, driveway, station wagon with the rear door open | Dad holding the carrier (baby + puppy inside) by its handle; Mom waving |
| 5 (3:67–4:42) | 98 | High-angle close-up into the carrier | Baby asleep; puppy lifting its head (`head_lift` clip) |
| 6 (4:42–6:00) | 128 | High aerial over Maple Street at night: lamps on, lit windows with dog silhouettes | — |

## Assets (headless Blender, `blender/lib/env.py`, built by `blender/scripts/build_environments.py`)
- 4 house variants (two-storey clapboard, porch, trim, shutters, chimney, gable roof). Each window pane is a separate `Window_<n>` mesh, so the engine can light chosen windows.
- Street lamp (lit and dead), picket fence segment, mailbox, maple tree (autumn and green), station wagon (rear door open), close-up wall window, kid's bedroom.
- 26 procedural textures (`pipeline/assets/env_textures.py`): siding, shingles, asphalt, concrete, grass, bark, leaves, wood floor, wallpaper, quilt, curtain, poster, pram tracks, fog, moth, dog silhouettes.

## Scene system (`src/scenes/`)
- `kit.tsx`:
  - asset and texture hooks; the renderer waits for all textures before Remotion captures a frame (fixes black ground);
  - composer render (RenderPass → UnrealBloom → ACES tone map), `Prop`, `lightWindows`, fog banks, sprites;
  - a seeded RNG, so there is no `Math.random`.
- `story001/MapleStreet.tsx`: reusable street layout (houses, walks, fences, mailboxes, trees, lamps) with options for a driveway gap, clearing space around parked objects, lit windows and dog silhouettes.
- `story001/Opening.tsx`: shots 1–6, driven by `stories/001-the-night-mailman/timeline.json`. Shot boundaries and caption words come from the storyboard. Camera moves follow the frame number.
- `Caption.tsx`: one-word caption (Fredoka Bold, OFL licence, thick outline, at 68% of frame height) plus a vignette and colour-wash grade.

## Fixed during refinement
- **Black or unlit ground:** textures loaded after the frame was drawn. The renderer now waits for them.
- **House windows invisible:** a solid frame box covered the glass. Frames are now four bars around a recessed pane.
- **Glare:** blown-out globe, spotlight and collar-tag flare. Lights are rebalanced, the halo is capped, and the tag is matte brass.
- **Clipping:** a street tree was clipping through the parked car; the layout now keeps space around it. A fence also blocked the family; the camera now sits inside the lawn line.
- **Contact:** the beagle sits on the sill, and every character is ground-snapped. Dad's carrier hangs from his hand attach points; the Mailman's gloves sit on the pram handle.

## Gaps versus the reference (honest comparison)
- **Prop density:** reference sets are much busier (bookshelves, plants, clutter, signage). Ours read clean but sparse.
- **Textures and shading:** the reference has higher-resolution textures and soft contact shadows that look like ambient occlusion. We have no AO yet; SSAO costs CPU time.
- **Shot 6 framing:** the storyboard says "top-down". From directly above you can't see front windows, so this is a high oblique aerial.
- **Shot 1 lens:** the Mailman sits at the curb, not dead centre, so the houses can appear behind him in a portrait frame.
