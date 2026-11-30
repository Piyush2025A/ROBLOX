# Style Bible: Roblox-style animated Shorts

Derived from analysis of 30 reference Shorts. Evidence, method and limitations are in [docs/reference/](reference/README.md).
**Our output is always 360 × 640 at 24 fps (9:16)**, defined in `config/video.json`.
The reference is a style benchmark only: every story, character, name, place and line we make must be original.

Evidence conventions: `[id @ m:ss]` points to a timestamp in a reference video (see [per-video.md](reference/per-video.md)).
"Measured" means computed over all 253,034 frames or all 30 transcripts, as given in [metrics.md](reference/metrics.md).
"Observed" means seen during visual inspection. Anything that is a recommendation is labelled as such.

---

## 0. What the reference actually is (measured and observed)

| Property | Finding | Basis |
|---|---|---|
| Format | First-person narrated fable: one continuous voice-over, one-word burned-in captions, fast-cut 3D Roblox-avatar visuals | all 30 |
| Length | 121.6–178.7 s (median 160.0 s) | measured |
| Native frame rate | 24 videos at 60 fps, 6 at 30 fps; 9 of the 24 at 60 fps hold every animation pose for 2 frames (≈30 fps animation, repeat ratio 0.41–0.43) | measured |
| Resolution | 1080×1920 / 1078×1920 / 1080×1916 | measured |
| Render source | Roblox engine machinima: Roblox avatars, layered clothing, mesh hair, Roblox lighting (soft shadows, bloom, atmosphere). Not offline-rendered. | observed in all 30 |
| Narration | Starts on frame 0 in all 30 and covers 87–97% of runtime (median 91%) at 240–292 wpm (median 264). Each video ends on its last spoken word. | measured |
| Editing | Median shot 1.14 s (per-video median range 0.85–1.63), median 48 hard cuts per minute, first cut at a median of 1.33 s | measured |

Our 60-second adaptation (section 9) keeps these ratios, not their absolute durations.

---

## 1. Character bible

**Observed across all 30 videos:**
- **Body:** blocky avatars with a cylinder-ish or blocky head, rectangular torso and four limb blocks. Limbs stay straight and rigid through jumps and walks, with no visible elbow or knee bends `[OSJB5pn2OVA @ 0:36.1–0:37.1, 32-frame strip]`. That matches a **6-part rigid rig** (head, torso, 2 arms, 2 legs) with rotation only at the shoulders and hips.
- **Proportions (estimated from frames):** head ≈ 1 unit, torso ≈ 2 × 2 × 1, limbs ≈ 1 × 2 × 1. Overall the character is about 5 heads tall, and the head reads large in close-ups.
- **Faces are 2D decals, not modelled geometry.** Expressions change per shot by swapping the decal, with no in-between blending. Observed set: neutral dot eyes, smile, smug grin, open "O" shock with raised brows, gritted teeth, wobbly worried mouth, closed-eye sleep with floating "z", stacked blue tear drops (crying), sweat drop, pink blush marks, heart eyes, angry brows `[27ElpHj_aDw, I9pljg6nrJI, l6uyKGKQALQ sheets]`. A faceless head (no decal) is used for uncanny figures `[gQw_WLL_fdg bus driver]`.
- **Clothing and texture:** knit/cable sweaters, plaid flannel, hoodies, puffer coats and baggy jeans as layered meshes with visible fabric texture (knit, plaid). Mesh hair (messy fringe, long hair, beards).
- **Recurring protagonist:** an orange messy-haired avatar in a cream knit sweater with brown trousers appears in most videos. Costume and accessories change per world (goggles and scarf `[0iBC3Q5CZQw]`, elf ears and hat `[dhJQaoRclX4]`, aged-up beard and glasses `[jSQfSPXQsEA]`, beanie with ear flaps `[uwfAd08q_U0]`). That gives one recognisable channel mascot plus per-episode variants.
- **Variant by decal or accessory:** "possessed" uses the same avatar with red glowing eyes and pale skin `[l6uyKGKQALQ]`; a "copy" person uses a fixed smile `[pwipzRBq-WE]`; weight gain is shown by attaching a sphere belly `[AjarDxiy4tE]`.
- **Creatures (one per video):** an everyday object or icon turned monster: elevator `[UyO55h_H5aM]`, Santa `[dhJQaoRclX4]`, teddy bear `[zJp0BTjm5oY]`, unicorn `[QTxn50_t4aA]`, clown/mime `[pwipzRBq-WE]`, worm `[AjarDxiy4tE, l6uyKGKQALQ]`, leaf/moss giant `[5WtSJKCEnDs]`, straw yokai `[I-HgPcZ2ilA]`. Built from primitives with a few striking features (button eyes, ring of teeth, red emissive eyes) and scaled 3–10× a human.
- **State shown above the head:** floating hearts as a life counter `[mnBWAVMBFSI]` and a personal rain cloud `[-w44UspAucE]` turn an invisible rule into visible state.

**Our implementation (recommendation):**
- Build our own original mascot and cast in Blender. Use the same "blocky collectible avatar" language but different silhouettes, colours, names and costumes. Do not reproduce the orange-haired protagonist or any specific reference character.
- Rig: 6 bones (`torso` root, `head`, `arm.L/R`, `leg.L/R`) with rigid weights, the same as our existing `blender/scripts/smoke_export_glb.py`. Export as GLB with named actions.
- Faces: a texture atlas of 16–24 expression decals (PNG, 256×256 per cell). Swap by setting the UV offset on the face material per frame in R3F, with no blendshapes.
- Accessories (hats, glasses, beards, bellies) as separate GLB parts attached to the `head` or `torso` bone, so one base avatar yields many characters.

## 2. Animation bible

**Measured or observed:**
- **Cadence:** 15 of 30 videos animate at 30 fps or below (6 native 30 fps plus 9 where 60 fps files hold each pose for 2 frames). The other 15 show unique motion at 46–60 fps. Our 24 fps mandate is therefore within the reference's visual range; at our frame rate there's no reason to animate "on twos".
- **Locomotion:** the walk/drag cycle is a simple 2-pose limb swing with a forward lean `[0iBC3Q5CZQw @ 0:34.8–0:36.1, 40-frame strip]`. A full cycle takes about 0.5 s, and the subject crosses about 45% of frame width in 1.3 s on a locked-off wide.
- **Action is sold by the cut, not the animation:** jumps are a 1-shot pose-to-lens move ending in a cut `[OSJB5pn2OVA @ 0:36.4]`. Impacts are 3 hard cuts in about 0.4 s with camera jumps and a 2D flash and smoke-puff sprite lasting about 10 frames `[27ElpHj_aDw @ 2:07.9–2:08.7, every-frame strip]`.
- **Gestures:** arms raised (shock or celebration), pointing, hugging (two avatars pressed together), carrying props, sitting and lying. Poses are mostly held while the camera moves.
- **Secondary motion:** particles (snow, embers, sparkles, confetti), breath puffs, floating icons bobbing. Very little cloth or hair simulation is visible.

**Our implementation:**
- Author a small reusable action library in Blender: `idle`, `walk`, `run`, `point`, `arms_up`, `cower`, `sit`, `lie`, `hug_pair`, `carry`, `fall`. Each is 12–24 frames at 24 fps, exported per GLB.
- Drive everything from `useCurrentFrame()` (`AnimationMixer.setTime(frame / fps)`) for determinism, per CLAUDE.md.
- Impact recipe: 2–3 hard cuts within 8–10 frames, plus a 4–6 frame emissive flash sprite and smoke-puff sprite, plus a caption word change on each cut.

## 3. Environment bible

**Observed:**
- **One "rule-bound place" per episode** with a recognisable silhouette: a radial town around a furnace `[0iBC3Q5CZQw]`, a raft city of roped boats `[kLr2hKA2uTA]`, an island town behind a buoy line `[8H-aT3Cbrko]`, a walled town with a gate `[n6RPnjF2glg]`, a snowy mountain village `[uwfAd08q_U0]`, an abandoned zone `[-JV8En1ONuM]`.
- Sets are built from simple primitives with **material textures** (wood planks, brick, cobblestone, thatch, plaster, snow), plus fences, lamp posts, string lights and bunting.
- **Diegetic text carries exposition:** town signs with name and founding year (e.g. a "VILLAGE · SINCE 1026" plaque `[uwfAd08q_U0 @ 0:18]`), rule posters, chalkboards, tally boards, calendars with red Xs, digital clocks (3:00, 12:00), phone screens, newspapers and population plaques `[n6RPnjF2glg @ 0:03.5]`. Each is held about 1–1.5 s while narration continues.
- Interiors are small, warm and dense with props. Exteriors are wide, with large-scale props (a giant scale, a furnace, a tower) as visual anchors.

**Our implementation:** a Blender kit of modular, primitive-based pieces (house, fence, lamp, sign, door, barrel, tree, rock, water plane) with original texture maps. Signs are Blender planes with a texture rendered from HTML or Canvas, so text stays editable per story.

## 4. Lighting and VFX bible

**Measured:** per-video mean luma ranges from 50.7 to 132.2 on a 0–255 scale (median 102), and mean saturation is high (median 144 of 255). Videos are either dark-night (luma 50–80) or bright-day (luma 110–132).

**Observed recurring looks:**
1. **Warm/cool contrast:** warm orange practicals (lanterns, windows, fire, canvas tents) against cold blue night or snow `[uwfAd08q_U0 tent, I-HgPcZ2ilA lanterns, UyO55h_H5aM]`.
2. **A colour script per location** that also carries meaning: home is warm and the antagonist's place is cold blue `[0iBC3Q5CZQw, -w44UspAucE]`; a safe zone is pastel and outside the line is grey `[8H-aT3Cbrko]`.
3. **Flashbacks** are graded sepia or desaturated warm `[27ElpHj_aDw @ 1:01–1:08, kLr2hKA2uTA, n6RPnjF2glg]`.
4. **Strong bloom on emissives:** neon chains `[2U7jPU0kw6Q, pwipzRBq-WE]`, red creature eyes, glowing hearts, portals `[zJp0BTjm5oY]`.
5. Soft shadows, light fog and atmosphere on exteriors; film grain or noise on very dark scenes `[27ElpHj_aDw night forest]`.
6. **VFX vocabulary:** particles (snow, embers, sparkles, confetti, falling petals), breath vapour, expanding white shockwave rings `[l6uyKGKQALQ @ 1:56–2:49]`, refractive bubbles `[-JV8En1ONuM]`, swirl portals, splashes, flash frames (up to 6 per video, `[5WtSJKCEnDs]`) and strobe colour flicker for alarms `[_fjciVP5iWc]`.

**Our implementation:** Three.js `MeshStandardMaterial` with emissive maps; `PCFSoftShadowMap`; post-processing with bloom, colour grade (a LUT or simple lift/gamma/gain per scene) and vignette, plus optional grain for night scenes. Particles use instanced quads driven by frame number with a seeded RNG. Provide 4 lighting presets: `day_warm`, `night_blue_practicals`, `interior_warm`, `flashback_sepia`. Note that CPU WebGL (SwiftShader) makes heavy post-processing expensive, so benchmark each effect.

## 5. Camera bible

**Measured** (optical-flow labels over 4,463 detector shots): push-in 34%, static 27%, subject motion 18%, pull-out 6%, tilt-up 5%, pans 8% (left and right), tilt-down 3%.

**Observed:**
- **Slow push-in by default:** almost every dialogue or reaction shot drifts forward a few percent.
- **Angles:** extreme close-ups on faces (a single face filling the frame), low angles looking up at creatures and towers, top-down overheads (aerial establishing shots of towns, beds, ritual circles `[kLr2hKA2uTA @ 0:00.5, 5qy6Mw9TTWo]`), over-the-shoulder, and toy-scale floor-level cameras `[ecIm5i4dMu4]`.
- **Openers:** the first shot is a wide or aerial establishing shot or the premise image, and the first cut comes at a median of 1.33 s.
- **Transitions:** hard cuts almost exclusively. Fades are rare (a 3-frame dissolve was seen once `[27ElpHj_aDw @ 2:08.6]`), alongside jump-into-lens cuts, flash frames and whip pans in chases.
- **Handheld drift and shake** on tense beats. The scene detector over-splits these, so they're excluded from cut statistics (see the methods section of [README.md](reference/README.md)).

**Our implementation:** a camera rig component with props `{shot: 'ECU'|'CU'|'MS'|'WS'|'AERIAL', angle: 'low'|'eye'|'high'|'top', move: 'push'|'pull'|'static'|'pan'|'tilt'|'shake', amount}`. A push-in default is 4–8% dolly over the shot, with ease-in-out. Shake is a seeded noise of 0.5–1.5° (no `Math.random`).

## 6. Caption bible

**Observed and measured:**
- **One word at a time**, matched to the spoken word: the caption changes exactly on word boundaries (word duration median 0.18 s, interquartile range 0.12–0.26 s).
- **Style:** lowercase as spoken (proper nouns capitalised), bold white rounded sans-serif, a thick black outline about 6 px at 1080 width, and a soft drop shadow down-right `[l6uyKGKQALQ @ 0:10.5, native-resolution crop]`.
- **Placement:** horizontally centred, vertical centre about 68% down the frame, with glyph height about 4% of frame height. Present on every shot of all 30 videos.
- Numbers are shown as numerals ("400", "1961", "3:00am"). Sound words are captioned like any other word ("dong", "crack", "clank").
- No title cards, intro or outro screens, and no on-screen channel branding. The channel name appears only as a diegetic prop in some videos.

**Our implementation (Remotion):** a `<WordCaption>` component fed by word timestamps (from ElevenLabs alignment or Whisper). At 360×640, use a font size of about 30 px, a 3–4 px stroke via paint-order stroke and a 2 px shadow, with the centre at y ≈ 435 px. Licence an original free font with a similar feel (e.g. an OFL rounded bold sans), and do not copy branding.

## 7. Audio bible

**Measured:**
- Integrated loudness is −17.2 to −16.8 LUFS (very consistent, median −17.1), loudness range 1.8–5.7 LU (heavily compressed), true peak median −0.85 dBFS.
- **A continuous bed under the voice:** the level in gaps between words is −24.8 to −27.4 dB, against speech at about −17.5 dB. That's roughly 9 dB under the voice, with no silences below −40 dB anywhere in all 30 videos (gap levels measured on 28; the 2 dash-prefixed IDs were transcribed later). It's most likely a music or ambience bed, but the source can't be identified from levels.
- Onset density is 1.58–1.90 per second (dominated by syllables and hits).
- The narration voice is a single first-person young narrator (a "kid/teen" voice) at about 264 wpm, which is very fast and possibly time-compressed.

**Observed from captions:** sound words such as "dong", "crack", "clank" and "bang" coincide with flash frames and impact cuts, which suggests synchronised SFX hits.

**Our implementation:** voice from ElevenLabs (later) at a natural pace, optionally time-compressed by up to about 1.15× with FFmpeg `atempo`. Use a licensed or original music bed ducked about 9–10 dB under the voice, plus SFX on impacts. FFmpeg `loudnorm` to **−14 LUFS** (our standing target, about 3 dB louder than the reference; keep it, or match −17 if preferred) with true peak at or below −1.5 dBTP.

## 8. Storytelling bible

**Measured** (all 30 transcripts):
- **Opening formula, 30 of 30:** the first words are "In this world, …", "In this town, …", "In our village/town, …" or "On Mount …", followed by a one-sentence impossible rule. Examples (paraphrased): the fish go fishing for us; nobody has died in 300 years; one person has to watch you at all times.
- **"You see,"** follows as the explanation pivot in 28/30. **"But"** appears in 28/30, "never" in 23/30, "until" in 18/30, "that night" in 16/30 and "that's when" in 15/30.
- **First-person narrator in 30/30.** Ages or years are stated in 14/30 (turning 12, 17, 18 or 70; "400 years ago").

**Observed structure (all 30):**
1. **Rule:** the world's single strange law (0–5 s), shown immediately in a premise image.
2. **Normal under the rule:** how people live with it (signs, rituals, counters).
3. **Personal stake:** a loved one (mom, dad, brother, best friend, grandma) becomes the target.
4. **Investigation or defiance:** a night sneak-out, a hidden room, documents found.
5. **Reveal:** the rule hides a worse truth (a conspiracy, a hoarded resource, people turned into fuel).
6. **Climax:** the hero acts (rings the bell, swaps the rope, smashes the pipes).
7. **Ending twist in the last 1–3 sentences:** a self-sacrifice `[AjarDxiy4tE, jSQfSPXQsEA]`, a loop or cliffhanger `[5WtSJKCEnDs, zJp0BTjm5oY]`, a narrator self-reveal `[uwfAd08q_U0]`, a bittersweet cost `[mnBWAVMBFSI, 27ElpHj_aDw]` or a just comeuppance `[dhJQaoRclX4, ecIm5i4dMu4]`.

Tone is split between dread endings and warm or just endings. Settings and creatures repeat the "everyday thing becomes deadly" pattern.

## 9. Adapting 2–3 minutes into our 60-second Short (recommendation)

Reference median: 160 s, 264 wpm, about 704 words, about 128 hard cuts.
At 60 s and 24 fps (1,440 frames):

| Beat | Time | Frames @24 | Words (≈250 wpm) | Shots (≈1.1 s median) |
|---|---|---|---|---|
| Rule hook ("In this …") with premise image | 0–4 s | 0–96 | ~16 | 3 (first cut ≤ 1.3 s) |
| Life under the rule (signs, counter) | 4–14 s | 96–336 | ~42 | 9 |
| Stake: loved one targeted | 14–24 s | 336–576 | ~42 | 9 |
| Night investigation leads to reveal | 24–42 s | 576–1008 | ~75 | 16 |
| Climax action (impact cut bursts) | 42–54 s | 1008–1296 | ~50 | 12 |
| Twist in the last 1–2 sentences, ending on the final word | 54–60 s | 1296–1440 | ~25 | 4 |
| **Total** | 60 s | 1,440 | **~250 words** | **~53 shots** |

Rules: one rule, one loved one and one reveal. Cut the second investigation loop and secondary characters that long-form videos carry. Keep one diegetic text insert per act (3–4 total). Keep narration on from frame 0 to the last frame.

## 10. Production map to our stack (recommendation)

| Need | Tool | Approach |
|---|---|---|
| Avatars, creatures, sets, props | Headless Blender 4.5 | Python generators of primitive meshes, materials and a 6-bone rigid rig; GLB export with actions |
| Expressions | Blender plus R3F | Decal atlas and a UV-offset swap per frame |
| Animation and cameras | Three.js / R3F in Remotion | `AnimationMixer.setTime(frame / fps)`; camera rig presets; seeded noise |
| Lighting and VFX | Three.js | Standard materials, emissive, soft shadows, bloom, grade presets, instanced particles |
| Captions | Remotion | One-word caption from word timestamps |
| Diegetic text | Blender plane plus Canvas texture | Editable per story |
| Voice | ElevenLabs (later) | First-person young narrator; word timestamps for captions |
| Mix and master | FFmpeg | Music bed −9 dB under voice, SFX on cuts, loudnorm, h264 yuv420p 360×640 at 24 fps |
| QA | `pipeline.probe` plus `pipeline.reference.analyze` | Run our own renders through the same analyzer and compare against [metrics.md](reference/metrics.md) targets |

**Render cost** (CPU baseline from `docs/benchmark-cpu-baseline.md`): about 14 fps, so 1,440 frames take about 1.7 min plus scene complexity. Heavy bloom, shadows and particles will slow this down; budget and benchmark per scene.
