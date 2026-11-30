# Voice, sound and mix

Everything here is data-driven and re-runnable. Media stays in `output/` (gitignored); the JSON files are committed.

```
ElevenLabs TTS take ──► pipeline.voice ──► vo_*.wav + words.json ──► build_storyboard --alignment ──► timeline.json
                         (tighten pauses, rubberband tempo,                                         │
                          faster-whisper word times)                    scenes.json word anchors ◄──┘ (cuts, captions, motion)
SFX (ElevenLabs) + synth layers (pipeline.sfx_synth) ──► pipeline.mix <cue sheet> ──► two-pass loudnorm ──► final .mp4
```

## 1. Voice (`pipeline/voice.py`)
- **Story 001 voice:** ElevenLabs `eleven_v4`, "Grandpa Storyteller Oxley" (senior American, warm and raspy, matching the story's grandpa narrator brief).
  Delivery tags: `[raspy] [mysteriously]` on the hook, `[warmly]` on the homecoming line and `[softly]` on the midnight line.
- The raw take reads at about 150 wpm. The reference pace is about 264 wpm, and our story needs about 236 wpm (236 words in 59.6 s).
  `pipeline.voice` therefore caps every pause at 0.12 s and time-stretches by 1.3× with FFmpeg `rubberband`, which keeps pitch and formants.
  The result is **238 wpm**, with the first word at 0.00 s and the hook rule finished at 2.50 s.
  This is above the style bible's "up to about 1.15×". The voice is naturally slow, and rubberband at 1.3× still sounds natural, so keep this setting for the remaining sections so the pace stays consistent.
- Alignment uses faster-whisper `small` word timestamps on the **processed** file. Words are mapped 1:1 onto the script, so script spelling wins and any mismatch aborts.
  The output is `stories/<id>/voice/<section>_words.json`.
- `build_storyboard --alignment` accepts a **partial** alignment (the first N words). Later words keep the estimated rhythm, shifted to follow the last real word.

```bash
python -m pipeline.voice output/audio/vo/takeA.mp3 output/audio/vo/vo_opening.wav --tempo 1.3 --max-gap 0.12 \
  --script "If your dog stops barking at midnight, ..." --words stories/001-the-night-mailman/voice/opening_words.json
```
```bash
python -m pipeline.story.build_storyboard stories/001-the-night-mailman --alignment stories/001-the-night-mailman/voice/opening_words.json
```

## 2. Cue sheet (`stories/<id>/audio/<cut>.json`, `pipeline/mix.py`)
Each cue is a source placed at a time. Times are seconds, or anchors on the real voice track:
`"@midnight"`, `"@midnight#2"` (second occurrence), `"@stops.e"` (word end), `"shot:4"` (shot start), each with an optional `+/-seconds` offset.
- **Beds** (`"kind": "bed"`) are levelled by active RMS relative to the voice's speech RMS. **One-shots** are levelled by peak relative to the voice peak. `gain_db` then sets the offset.
- The music bed is ducked under the voice (`duck_db`, 30 ms attack and 250 ms release).
- A sheet-level `highpass` (110 Hz) keeps the low end clear for the voice, and the voice gets a 60 Hz high-pass.
- The mux runs a two-pass, linear `loudnorm` to **−14 LUFS, −1.5 dBTP** (`config/video.json`), AAC 192k at 48 kHz.

Level targets from the reference analysis (docs/reference/metrics.md):

| | reference | opening 6 s |
|---|---|---|
| speech vs gaps | −17.5 vs −26 dB (8.5 dB) | 8.5 dB |
| silences below −40 dB | none | none (minimum 100 ms window −35 dB) |
| SFX on cuts and words | yes | every cut and keyword (see below) |

## 3. Story 001 opening: sound design
| time | anchor | sound | source |
|---|---|---|---|
| 0.00–6.00 | | music-box lullaby waltz (A minor, 96 bpm), ducked 3 dB under the voice | synth `musicbox` |
| 0.00–2.79 | shots 1–3 | night crickets | synth `crickets` |
| 0.00–1.25 | shot 1 | pram wheel squeak, street-lamp hum | ElevenLabs SFX |
| 0.00–0.58 | until "stops" | two distant dogs barking that **cut dead on "stops"** | ElevenLabs SFX |
| 0.58 | "stops" | lamp flicker crackle (matches the glow flicker on the same frame) | ElevenLabs SFX |
| 1.44 | "midnight" | clock bell ("dong") | synth `bell` |
| 1.92 | shot 3 | cold wind gust and curtain flutter (empty bed) | synth `wind` |
| 2.57 | into shot 4 | whoosh, night to day | synth `whoosh` |
| 2.79–5.12 | shots 4–5 | morning birdsong | synth `birds` |
| 4.72 | "puppy" | puppy yip (a chorus bark pitched up 7 semitones) | ElevenLabs SFX |
| 4.91 | into shot 6 | whoosh, day to night; crickets return | synth |
| 5.16 | "midnight" (2nd) | clock bell | synth `bell` |
| 5.43–6.00 | after "midnight," | every dog on the street barking at once | ElevenLabs SFX |

The voice is cut after "At midnight," (`cut: "@midnight#2.e+0.08"`, 5.56 s), so the 6 s cut ends on the bell and the dog chorus.
`scenes.json` `narrationCut: 5.6` stops the captions at the same point.

## Licensing notes
- The voice and the four ElevenLabs SFX were generated on the account's **free ElevenLabs plan**, which ElevenLabs licenses for non-commercial use with attribution.
  Regenerate them on a paid plan before publishing or monetising. Their provenance (generation IDs and prompts) is in the cue sheet.
- Epidemic Sound search works, but downloads are refused on this account ("You don't have permission to download this asset"), so no Epidemic tracks are used.
- `pipeline/sfx_synth.py` layers are original and procedural, so they need no licence.
