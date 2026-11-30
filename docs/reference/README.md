# Reference analysis: status and procedure

**Status (2026-11-30): BLOCKED at acquisition. Download (yt-dlp) and in-browser playback (Shorts page, embed, IFrame API) are both refused. 0 of 30 videos, 0 frames analyzed.**
No style findings have been written yet. Anything written without the actual videos would be guesswork.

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

## Why acquisition is blocked
From this cloud container, yt-dlp 2026.11.23 (with the node JS runtime) can list the channel,
but every video request returns `HTTP 429 Too Many Requests` and then
`Sign in to confirm you're not a bot`. YouTube requires an authenticated session for this IP.
Following the instruction not to bypass restrictions, no cookies, account sessions, proxies or
IP rotation were used.

## Browser playback attempt (2026-11-30): also blocked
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

## Procedure once videos are available (permitted source only)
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
