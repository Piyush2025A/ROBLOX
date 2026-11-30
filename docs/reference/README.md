# Reference analysis: status and procedure

**Status (2026-11-30): COMPLETE. 30 of 30 videos analysed.** The videos were supplied by the project owner via a link-shared Google Drive folder, downloaded byte-identical (sizes verified against Drive) and fully decode-verified. They're stored locally in `reference/videos/` and never committed.

| Count | Value | What it means |
|---|---|---|
| Videos processed | **30** | all of the latest 30 Shorts listed below |
| Frames decoded at native FPS | **253,034** | every frame, 24 videos at 60 fps and 6 at 30 fps, original resolution |
| Frames computationally analysed | **253,034** | per-frame luma, contrast, saturation, colourfulness, frame difference and repeat detection for all frames; Farneback optical flow on every non-cut, non-repeated frame; shot detection, palette, loudness, onsets |
| Frames written to disk for inspection | 13,389 shot keyframes (first/mid/last × 4,463 detector shots, 360×640) + 4,718 one-per-second grid frames | intermediate, gitignored |
| **Frames visually inspected** | **4,748** | 4,463 shot middle frames (every detector shot of all 30 videos, on 154 contact sheets) + 272 consecutive frames in 8 animation/cut strips + 1 native-resolution caption frame + 12 evidence-sheet frames |
| Audio transcribed | 30 / 30 | faster-whisper `small`, English, word timestamps (78.4 min) |

Frame extraction is not visual understanding. Findings in the bibles marked *observed* come only from the 4,748 inspected frames; findings marked *measured* come from the 253,034-frame computational pass or the transcripts.

## Documents
- [metrics.md](metrics.md): cross-video measured statistics (generated)
- [per-video.md](per-video.md): findings for each of the 30 videos, with timestamps and transcript open/close lines
- Reference imagery (contact sheets, strips and the 12-frame evidence sheet) is kept **private** in `reference/` (gitignored) and is not published in this repository. Timestamps in the docs locate every piece of evidence in the source videos.
- [../style-bible.md](../style-bible.md): character, animation, environment, lighting/VFX, camera, caption, audio and storytelling bibles, the 60 s adaptation and the stack mapping

## Method
1. `scripts/reference_ingest.sh` runs `pipeline/reference/analyze.py` per video (resumable stages: visual, audio, whisper, summary).
2. `pipeline/reference/aggregate.py` re-derives cut and cadence statistics from per-frame data and writes `metrics.md`.
3. Every shot's middle frame was viewed on contact sheets (8×4 tiles at 160×284, labelled with shot number, timestamp, duration and camera label). Notes were written per video before moving on.
4. Consecutive frames were viewed with `pipeline/reference/strip.py` for 8 sequences (hook, jump, impact, walk, chase/flash, handheld tilt, two cut-alignment checks).
5. Transcripts were cross-checked against the frame-based reading; where they conflicted, the transcript governs (3 endings corrected).

## Limitations and corrections
- **Scene detection over-splits** continuous fast camera moves, handheld drift and alarm strobes into many "0.1 s shots" (verified on strips at I9pljg6nrJI 3.85–5.15 s and ecIm5i4dMu4 112.9–114.3 s). Shot statistics therefore use a stricter hard-cut test; raw detector counts appear only as "detector shots".
- **Detector cut positions can be off by 1–3 frames** on 30 fps files (verified 8H-aT3Cbrko 0.9–1.4 s). The hard-cut test searches ±3 frames. One video (8H-aT3Cbrko) still reports a first cut at 9.2 s because its opening is a continuous aerial move with fast scene changes; treat its first-cut value as unreliable.
- Camera-move labels are heuristic (median optical flow at 180×320) and only indicative.
- Whisper `small` transcripts may contain word errors (e.g. names); timing is word-level. All 30 report the first word at 0.0 s.
- Inspection used mid-shot frames; very short events inside shots may be missed except in the 8 strips.
- The music bed was detected from level only (inter-word gaps about 9 dB under speech). Instruments and tracks were not identified, and no audio was listened to.
- Character proportions are visual estimates, not measured from geometry.
- The bible describes the reference for style only. Story summaries in per-video.md must not be reused.

## Target set: latest 30 Shorts from @Gneef (listed 2026-11-30 via `yt-dlp --flat-playlist`)
| # | id | title |
|---|---|---|
| 1 | gQw_WLL_fdg | Stop 13 📍 |
| 2 | NpE4IldT0bA | The Moon's Face 🌖 |
| 3 | n6RPnjF2glg | One Must Go 🕯️ |
| 4 | -w44UspAucE | Stay Sad 🌧️ |
| 5 | mnBWAVMBFSI | Three Lives ❤️ |
| 6 | 27ElpHj_aDw | Line Of Sight 👁️ |
| 7 | l6uyKGKQALQ | Soul Sucker 🦠 |
| 8 | kLr2hKA2uTA | Feed The Mouths 🐟 |
| 9 | I9pljg6nrJI | The Dancer 💃 |
| 10 | jSQfSPXQsEA | Devil's Steps 👿 |
| 11 | dhJQaoRclX4 | Elves 🎄 |
| 12 | QTxn50_t4aA | No Babies Allowed 🍼 |
| 13 | VoQxo5UdCBw | The Winter Games ❄️ |
| 14 | 2U7jPU0kw6Q | Love Chains 💘 |
| 15 | ecIm5i4dMu4 | Toys! 🦖 |
| 16 | _fjciVP5iWc | The Facility ☢️ |
| 17 | YLexXtj0V6Q | Three Knocks 🚪 |
| 18 | 8H-aT3Cbrko | The Perfect Town 🌈 |
| 19 | -JV8En1ONuM | The Callers ⚠️ |
| 20 | 0iBC3Q5CZQw | The Haven Method 🔥 |
| 21 | JngwoSrXXvI | The Garden 🌸 |
| 22 | pwipzRBq-WE | Mr. Giggles 🎟️ |
| 23 | uwfAd08q_U0 | Mount Kaerazu ⛷️ |
| 24 | zJp0BTjm5oY | The Prize 🧸 |
| 25 | I-HgPcZ2ilA | The Carrier 🏮 |
| 26 | UyO55h_H5aM | The Operator 🔔 |
| 27 | 5WtSJKCEnDs | Hide And Seek 🌲 |
| 28 | 5qy6Mw9TTWo | Magnolia 💮 |
| 29 | OSJB5pn2OVA | Fishing 🎣 |
| 30 | AjarDxiy4tE | The Worm 🪱 |

Observation from titles only (not analysis): every title is a short phrase plus a single emoji,
which points to an episodic horror/mystery anthology format.

## Earlier acquisition attempts (superseded)

### Why direct YouTube acquisition was blocked
From this cloud container, yt-dlp 2026.11.23 (with the node JS runtime) can list the channel,
but every video request returns `HTTP 429 Too Many Requests` and then
`Sign in to confirm you're not a bot`. YouTube requires an authenticated session for this IP.
Following the instruction not to bypass restrictions, no cookies, account sessions, proxies or
IP rotation were used.

### Browser playback attempt (2026-11-30): also blocked
I tested this on one Short (`gQw_WLL_fdg`, "Stop 13") with Playwright and headless Chromium, as an ordinary
unauthenticated visitor with no spoofing, stealth or cookies:

| Method | Result |
|---|---|
| `youtube.com/shorts/<id>` page | HTTP 200, but the player shows **"Sign in to confirm you're not a bot"**. The `<video>` element never gets a source (`readyState 0`), so there are 0 frames to capture. |
| `youtube.com/embed/<id>` opened directly | **Error 153** (player configuration: no embedding page/referrer). |
| Official IFrame Player API on a local host page | API loads, metadata works (duration 150 s), then **Error 150** ("Video unavailable: This content isn't available"). Playback refused. |

No frames could be captured, so 0 videos and 0 frames were visually analyzed.
Going further would mean evading the bot check (user-agent or fingerprint spoofing, residential proxies,
account cookies), which was deliberately not attempted.

## Re-running the analysis (permitted sources only)
1. Place files in `reference/videos/<video_id>.mp4` (gitignored).
2. Run `bash scripts/reference_ingest.sh`. It runs `pipeline/reference/analyze.py` on each video:
   - decodes **every frame at native FPS** and writes them to `reference/analysis/<id>/frames/`
   - per-frame metrics: luma, contrast, saturation, colourfulness, frame difference, Farneback optical flow
     (magnitude, pan dx/dy, radial divergence for zoom/push)
   - shot detection (PySceneDetect), shot durations, camera-move label per shot
   - dominant palette (k-means), EBU R128 loudness, silences, onset density (SFX/hits)
   - Whisper word-level transcript (dialogue, hook wording, caption timing)
   - contact sheets: one frame per shot, plus a 1 fps grid
3. Then `pipeline/reference/aggregate.py` writes `docs/reference/aggregate.md` (cross-video metrics).
4. Next comes manual inspection of the contact sheets and key sequences, which produces `docs/reference/analysis.md`
   (per-video findings with timestamps) and `docs/style-bible.md` (recurring techniques mapped to Blender, Three.js, Remotion and FFmpeg).

Tooling was self-tested on our own smoke render (48/48 frames, loudness measured at −14.0 LUFS, matching the target).
