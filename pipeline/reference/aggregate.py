"""Cross-video comparison of reference analyses -> docs/reference/metrics.md (committed)
and reference/analysis/aggregate.json (local).

Re-derives from per-frame data (frames.csv.gz) so metrics can be refined without re-decoding video:
  * hard cuts: detector cut whose frame-diff spike is >= HARD_RATIO x the median diff of the
    surrounding 12 frames. Continuous fast camera moves (handheld drift, whip pans) produce many
    detector "cuts" with ratio ~4-5; real cuts measured 15-75 (validated on strips, see docs).
  * held/duplicate frames: diff < 0.1 (true repeats); animation cadence = unique-frame rate inside
    shots that move.
  * words per minute / speech ratio / hook timing from Whisper transcripts.
"""
import csv
import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "reference" / "analysis"
HARD_RATIO = 8.0
DUP = 0.1


def per_video(vid: str) -> dict:
    d = A / vid
    s = json.loads((d / "summary.json").read_text())
    meta = json.loads((d / "meta.json").read_text())
    fps = meta["fps"]
    rows = list(csv.DictReader(gzip.open(d / "frames.csv.gz", "rt")))
    diff = np.array([float(r["diff"]) for r in rows])
    cut = np.array([int(r["cut"]) for r in rows])
    mag = np.array([float(r["flow_mag"]) for r in rows])
    luma = np.array([float(r["luma"]) for r in rows])
    n = len(rows)

    hard = []
    for c in np.where(cut == 1)[0]:
        # detector index can be off by 1-3 frames (seen on 30 fps files): use the peak nearby
        lo, hi = max(1, c - 3), min(n, c + 4)
        i = lo + int(np.argmax(diff[lo:hi]))
        nb = np.r_[diff[max(1, i - 6):i], diff[i + 1:i + 7]]
        if diff[i] / (np.median(nb) + 0.5) >= HARD_RATIO and (not hard or i - hard[-1] > 2):
            hard.append(i)
    bounds = [0] + hard + [n]
    shot_len = np.diff(bounds) / fps

    # animation cadence: within non-cut frames that show motion, fraction of true repeats
    moving = (cut == 0) & (np.arange(n) > 0)
    rep = (diff < DUP) & moving
    active = moving & (mag > 0) | rep
    # unique-frame rate during sequences with motion (exclude long static holds)
    win = int(fps)
    uniq_rates = []
    for a in range(1, n - win, win):
        seg = slice(a, a + win)
        if cut[seg].any():
            continue
        changed = (diff[seg] >= DUP).sum()
        if changed > 0.3 * win:          # second with real motion
            uniq_rates.append(changed / (win / fps))
    cadence = float(np.median(uniq_rates)) if uniq_rates else None

    # flash frames: luma jump > 25 that returns within 8 frames
    flashes = 0
    for i in range(1, n - 8):
        if luma[i] - luma[i - 1] > 25 and np.min(np.abs(luma[i + 1:i + 9] - luma[i - 1])) < 8:
            flashes += 1

    tr_p = d / "transcript.json"
    words = speech = 0
    first_word_t = None
    hook = ""
    if tr_p.exists():
        tr = json.loads(tr_p.read_text())
        ws = [w for seg in tr["segments"] for w in seg["words"]]
        words = len(ws)
        speech = sum(seg["end"] - seg["start"] for seg in tr["segments"])
        if ws:
            first_word_t = ws[0]["s"]
            hook = "".join(w["w"] for w in ws if w["s"] < 3.0).strip()
    dur = meta["duration"]
    return {
        "id": vid, "fps": fps, "res": s["resolution"], "duration": round(dur, 2), "frames": n,
        "detector_shots": s["shots"], "hard_cuts": len(hard), "shots": len(hard) + 1,
        "median_shot": round(float(np.median(shot_len)), 2), "mean_shot": round(float(np.mean(shot_len)), 2),
        "p10_shot": round(float(np.percentile(shot_len, 10)), 2), "p90_shot": round(float(np.percentile(shot_len, 90)), 2),
        "cuts_per_min": round(60 * len(hard) / dur, 1), "first_cut": round(hard[0] / fps, 2) if hard else None,
        "cuts_first_10s": sum(1 for h in hard if h / fps < 10),
        "anim_cadence_fps": round(cadence, 1) if cadence else None,
        "repeat_ratio": round(float(rep.sum() / max(moving.sum(), 1)), 3),
        "flash_frames": flashes, "camera": s["camera_moves"], "mean_luma": s["mean_luma"], "mean_sat": s["mean_sat"],
        "palette": [p["hex"] for p in s["palette"][:5]], "lufs": s["lufs"], "lra": s["lra"], "true_peak": s["true_peak"],
        "onsets_per_sec": s["onsets_per_sec"], "words": words, "wpm": round(60 * words / dur, 1) if words else 0,
        "speech_ratio": round(speech / dur, 2) if speech else 0, "first_word_t": first_word_t, "hook_3s": hook,
    }


def q(v, p):
    return round(float(np.percentile(v, p)), 2)


def main():
    ids = sorted(p.parent.name for p in A.glob("*/summary.json") if p.parent.name != "_selftest")
    vids = [per_video(i) for i in ids]
    (A / "aggregate.json").write_text(json.dumps(vids, indent=1))
    keys = ["duration", "median_shot", "mean_shot", "cuts_per_min", "first_cut", "cuts_first_10s", "anim_cadence_fps",
            "repeat_ratio", "flash_frames", "mean_luma", "mean_sat", "lufs", "lra", "true_peak", "onsets_per_sec",
            "wpm", "speech_ratio", "first_word_t"]
    dist = {}
    for k in keys:
        v = [x[k] for x in vids if x[k] is not None]
        if v:
            dist[k] = {"min": q(v, 0), "p25": q(v, 25), "median": q(v, 50), "p75": q(v, 75), "max": q(v, 100)}
    cams = Counter()
    for x in vids:
        cams.update(x["camera"])
    tot_frames = sum(x["frames"] for x in vids)

    L = [f"# Reference metrics: {len(vids)} videos, {tot_frames:,} frames computed", "",
         "Generated by `pipeline/reference/aggregate.py` from per-frame data. Every frame of every video was decoded at native FPS.",
         f"Hard cut = detector cut whose frame-difference spike is ≥ {HARD_RATIO}× the median of the 12 surrounding frames "
         "(fast continuous camera moves score about 4–5×, real cuts 15–75×); the peak within ±3 frames of each detector mark is used. Shot statistics use hard cuts only.", "",
         "## Distribution across videos", "", "| metric | min | p25 | median | p75 | max |", "|---|---|---|---|---|---|"]
    for k, v in dist.items():
        L.append(f"| {k} | {v['min']} | {v['p25']} | {v['median']} | {v['p75']} | {v['max']} |")
    total_shots = sum(cams.values())
    L += ["", "## Camera-move labels (optical flow, detector shots)", "", "| label | shots | share |", "|---|---|---|"]
    for k, v in cams.most_common():
        L.append(f"| {k} | {v} | {v / total_shots:.0%} |")
    L += ["", "## Per video", "",
          "| id | fps | dur s | frames | hard cuts | median shot s | cuts/min | 1st cut s | anim fps | flashes | luma | LUFS | wpm | speech | 1st word s |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in vids:
        L.append(f"| {x['id']} | {x['fps']:.0f} | {x['duration']} | {x['frames']} | {x['hard_cuts']} | {x['median_shot']} | "
                 f"{x['cuts_per_min']} | {x['first_cut']} | {x['anim_cadence_fps']} | {x['flash_frames']} | {x['mean_luma']} | "
                 f"{x['lufs']} | {x['wpm']} | {x['speech_ratio']} | {x['first_word_t']} |")
    L += ["", "## Opening words (first 3 s, Whisper)", ""]
    for x in vids:
        L.append(f"- **{x['id']}**: {x['hook_3s'] or '(no transcript)'}")
    out = ROOT / "docs" / "reference" / "metrics.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n")
    print(f"AGGREGATED {len(vids)} videos / {tot_frames} frames -> {out}")


if __name__ == "__main__":
    main()
