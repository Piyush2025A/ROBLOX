"""Per-video reference analysis: automated pass over EVERY frame at native FPS.

Input : a local video obtained through a permitted method (see docs/reference/README.md).
Output: reference/analysis/<id>/   (gitignored; never commit)
  meta.json          ffprobe metadata (native fps, resolution, duration, codecs)
  shots.json         shot list (PySceneDetect ContentDetector) + per-shot metrics and camera label
  frames.csv.gz      per-frame metrics for ALL frames: luma, contrast, saturation, colourfulness,
                     abs-diff to previous frame, duplicate flag, Farneback optical flow
                     (magnitude, median dx/dy = pan/tilt, radial divergence = zoom/push)
  keyframes/         first/middle/last frame of every shot, 360x640 JPEG (for visual inspection)
  grid/              1 frame per second, 180x320 JPEG
  palette.json       dominant colours (k-means over 1 fps samples)
  audio.json         EBU R128 loudness, silences, onset density
  transcript.json    faster-whisper word-level transcript (stage "whisper", run separately)
  contact_shots_NN.jpg  paged sheets (8x4) of each shot's middle frame, labelled
  summary.json       roll-up for aggregate.py

Frames are analysed in memory; full-resolution frames are NOT all written to disk
(253k frames at 1080x1920 would need ~50 GB). Stages are resumable: each writes its own file
and is skipped if that file exists.

Usage: python -m pipeline.reference.analyze <video> --id <id> [--stages visual,audio,whisper,summary]
"""
import argparse
import csv
import gzip
import json
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

cv2.setNumThreads(1)

ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = ROOT / "reference" / "analysis"
SMALL = (180, 320)          # analysis resolution (w, h) - flow numbers are in these pixels
REF_FPS = 30.0              # flow is normalised to "pixels per 1/30 s" so 30/60 fps compare
DUP_DIFF = 0.6              # mean abs gray diff below this (at SMALL) => duplicate/held frame


def sh(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def ts(sec):
    return f"{int(sec // 60):d}:{sec % 60:05.2f}"


def ffprobe(path):
    info = json.loads(sh(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)]))
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["r_frame_rate"].split("/"))
    return {"width": v["width"], "height": v["height"], "fps": num / den, "fps_raw": v["r_frame_rate"],
            "duration": float(info["format"]["duration"]), "vcodec": v["codec_name"],
            "nb_frames": int(v.get("nb_frames", 0) or 0), "acodec": a["codec_name"] if a else None,
            "sample_rate": int(a["sample_rate"]) if a else None, "bit_rate": int(info["format"].get("bit_rate", 0))}


def detect_shots(path):
    from scenedetect import ContentDetector, detect
    scenes = detect(str(path), ContentDetector(threshold=27.0, min_scene_len=4))
    return [(s.get_frames(), e.get_frames() - 1) for s, e in scenes]


def label_camera(dx, dy, div, mag):
    """Camera-move label from shot-mean optical flow (px per 1/30 s at 180x320)."""
    if mag < 0.15:
        return "static"
    if abs(div) > 0.12 and abs(div) > 0.6 * max(abs(dx), abs(dy)):
        return "push-in" if div > 0 else "pull-out"
    if abs(dx) > 0.25 and abs(dx) >= abs(dy):
        return "pan-left" if dx > 0 else "pan-right"  # content moving right => camera pans left
    if abs(dy) > 0.25:
        return "tilt-up" if dy > 0 else "tilt-down"
    return "subject-motion"


def stage_visual(src, out, meta):
    fps = meta["fps"]
    norm = REF_FPS / fps
    shots = detect_shots(src)
    if not shots:
        shots = [(0, max(meta["nb_frames"] - 1, 0))]
    starts = {s for s, _ in shots}
    wanted = {}  # frame idx -> list of (kind, shot idx)
    for i, (s, e) in enumerate(shots):
        for kind, f in (("first", s), ("mid", (s + e) // 2), ("last", e)):
            wanted.setdefault(f, []).append((kind, i))
    (out / "keyframes").mkdir(exist_ok=True)
    (out / "grid").mkdir(exist_ok=True)

    h, w = SMALL[1], SMALL[0]
    ys, xs = np.mgrid[0:h, 0:w]
    rx, ry = xs - w / 2, ys - h / 2
    rnorm = np.hypot(rx, ry) + 1e-6
    cap = cv2.VideoCapture(str(src))
    rows, prev, idx, samples = [], None, 0, []
    step = max(1, round(fps))
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.resize(frame, SMALL, interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        b, g, r = [c.astype(np.float32) for c in cv2.split(small)]
        rg, yb = r - g, 0.5 * (r + g) - b
        row = {"frame": idx, "t": round(idx / fps, 4), "luma": round(float(gray.mean()), 2),
               "contrast": round(float(gray.std()), 2), "sat": round(float(hsv[..., 1].mean()), 2),
               "colourfulness": round(float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())), 2),
               "diff": 0.0, "dup": 0, "flow_mag": 0.0, "flow_dx": 0.0, "flow_dy": 0.0, "flow_div": 0.0,
               "cut": int(idx in starts and idx != 0)}
        if prev is not None:
            d = float(cv2.absdiff(gray, prev).mean())
            row["diff"] = round(d, 3)
            row["dup"] = int(d < DUP_DIFF)
            if not row["dup"] and not row["cut"]:
                flow = cv2.calcOpticalFlowFarneback(prev, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
                fx, fy = flow[..., 0] * norm, flow[..., 1] * norm
                row["flow_mag"] = round(float(np.hypot(fx, fy).mean()), 3)
                row["flow_dx"] = round(float(np.median(fx)), 3)
                row["flow_dy"] = round(float(np.median(fy)), 3)
                row["flow_div"] = round(float(((fx * rx + fy * ry) / rnorm).mean()), 3)
        if idx in wanted:
            img = cv2.resize(frame, (360, 640), interpolation=cv2.INTER_AREA)
            for kind, si in wanted[idx]:
                cv2.imwrite(str(out / "keyframes" / f"s{si:03d}_{kind}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if idx % step == 0:
            cv2.imwrite(str(out / "grid" / f"{idx // step:04d}.jpg"), small, [cv2.IMWRITE_JPEG_QUALITY, 85])
            samples.append(cv2.resize(small, (45, 80)))
        rows.append(row)
        prev = gray
        idx += 1
    cap.release()

    with gzip.open(out / "frames.csv.gz", "wt", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    shot_list = []
    for i, (s, e) in enumerate(shots):
        e = min(e, len(rows) - 1)
        seg = rows[s:e + 1]
        moving = [r for r in seg[1:] if not r["dup"] and not r["cut"]]
        m = lambda k: float(np.mean([r[k] for r in moving])) if moving else 0.0
        n = len(seg)
        uniq = n - sum(r["dup"] for r in seg[1:])
        shot_list.append({
            "index": i, "start_frame": s, "end_frame": e, "start": round(s / fps, 3), "end": round((e + 1) / fps, 3),
            "duration": round(n / fps, 3), "camera": label_camera(m("flow_dx"), m("flow_dy"), m("flow_div"), m("flow_mag")),
            "flow_mag": round(m("flow_mag"), 3), "flow_dx": round(m("flow_dx"), 3), "flow_dy": round(m("flow_dy"), 3),
            "flow_div": round(m("flow_div"), 3), "unique_frames": uniq,
            "effective_fps": round(uniq / (n / fps), 2) if n else 0,
            "mean_luma": round(float(np.mean([r["luma"] for r in seg])), 1),
            "mean_sat": round(float(np.mean([r["sat"] for r in seg])), 1),
            "cut_diff": seg[0]["diff"],
        })
    (out / "shots.json").write_text(json.dumps(shot_list, indent=1))

    px = np.concatenate([s.reshape(-1, 3) for s in samples]).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, labels, centers = cv2.kmeans(px, 10, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=10) / len(labels)
    pal = sorted([{"hex": "#%02x%02x%02x" % tuple(int(c) for c in centers[i][::-1]), "share": round(float(counts[i]), 3)}
                  for i in range(10)], key=lambda d: -d["share"])
    (out / "palette.json").write_text(json.dumps(pal, indent=1))

    # paged contact sheets of mid frames, 8 cols x 4 rows
    tw, th = 160, 284
    for page in range(0, len(shot_list), 32):
        chunk = shot_list[page:page + 32]
        sheet = Image.new("RGB", (8 * tw, ((len(chunk) + 7) // 8) * (th + 14)), "black")
        d = ImageDraw.Draw(sheet)
        for k, s in enumerate(chunk):
            im = Image.open(out / "keyframes" / f"s{s['index']:03d}_mid.jpg").resize((tw, th))
            x, y = (k % 8) * tw, (k // 8) * (th + 14)
            sheet.paste(im, (x, y + 14))
            d.text((x + 2, y + 1), f"#{s['index']} {ts(s['start'])} {s['duration']:.1f}s {s['camera'][:9]}", fill="yellow")
        sheet.save(out / f"contact_shots_{page // 32:02d}.jpg", quality=85)
    return len(rows)


def stage_audio(src, out):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(src), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summ = r[r.rfind("Summary:"):]
    grab = lambda pat: float(m.group(1)) if (m := re.search(pat, summ)) else None
    r2 = subprocess.run(["ffmpeg", "-v", "info", "-i", str(src), "-af", "silencedetect=n=-40dB:d=0.25", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r2)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r2)]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, dtype=np.float32)
    hop, win = 256, 1024
    frames = np.lib.stride_tricks.sliding_window_view(y, win)[::hop] * np.hanning(win)
    spec = np.abs(np.fft.rfft(frames, axis=1))
    flux = np.maximum(0, np.diff(np.log1p(spec), axis=0)).sum(axis=1)
    thr = np.median(flux) + 2.5 * flux.std()
    pk = np.where((flux[1:-1] > thr) & (flux[1:-1] >= flux[:-2]) & (flux[1:-1] >= flux[2:]))[0] + 1
    onsets = [round(float(p * hop / 16000), 3) for p in pk]
    # 1-second RMS envelope (dBFS) for dynamics / music-bed analysis
    sec = 16000
    rms = [round(float(20 * np.log10(np.sqrt(np.mean(y[i:i + sec] ** 2)) + 1e-9)), 1) for i in range(0, len(y) - sec + 1, sec)]
    dur = len(y) / 16000
    audio = {"integrated_lufs": grab(r"I:\s+(-?[\d.]+) LUFS"), "lra": grab(r"LRA:\s+(-?[\d.]+) LU"),
             "true_peak_dbfs": grab(r"Peak:\s+(-?[\d.]+) dBFS"),
             "silences": [{"start": s, "end": e} for s, e in zip(starts, ends)],
             "onsets": onsets, "onsets_per_sec": round(len(onsets) / dur, 2), "rms_db_per_sec": rms}
    (out / "audio.json").write_text(json.dumps(audio))


def stage_whisper(src, out, model_size):
    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=4)
    segs, info = model.transcribe(str(src), word_timestamps=True, language="en", vad_filter=True)
    segments = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                 "words": [{"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)}
                           for w in (s.words or [])]} for s in segs]
    (out / "transcript.json").write_text(json.dumps({"language": info.language, "model": model_size,
                                                     "segments": segments}, indent=1))


def stage_summary(out, meta, vid):
    shots = json.loads((out / "shots.json").read_text())
    audio = json.loads((out / "audio.json").read_text())
    tr = json.loads((out / "transcript.json").read_text()) if (out / "transcript.json").exists() else None
    n = sum(s["end_frame"] - s["start_frame"] + 1 for s in shots)
    durs = [s["duration"] for s in shots]
    cams = {}
    for s in shots:
        cams[s["camera"]] = cams.get(s["camera"], 0) + 1
    words = sum(len(s["words"]) for s in tr["segments"]) if tr else 0
    speech = sum(s["end"] - s["start"] for s in tr["segments"]) if tr else 0
    uniq = sum(s["unique_frames"] for s in shots)
    summary = {
        "id": vid, "frames_analyzed": n, "native_fps": meta["fps"], "resolution": f"{meta['width']}x{meta['height']}",
        "duration": meta["duration"], "shots": len(shots), "avg_shot_sec": round(float(np.mean(durs)), 2),
        "median_shot_sec": round(float(np.median(durs)), 2), "cuts_per_min": round(60 * (len(shots) - 1) / meta["duration"], 1),
        "first_cut_sec": shots[1]["start"] if len(shots) > 1 else None,
        "shots_first_10s": sum(1 for s in shots if s["start"] < 10),
        "camera_moves": cams, "unique_frame_ratio": round(uniq / n, 3),
        "effective_fps": round(uniq / meta["duration"], 2),
        "mean_luma": round(float(np.mean([s["mean_luma"] for s in shots])), 1),
        "mean_sat": round(float(np.mean([s["mean_sat"] for s in shots])), 1),
        "palette": json.loads((out / "palette.json").read_text())[:6],
        "lufs": audio["integrated_lufs"], "lra": audio["lra"], "true_peak": audio["true_peak_dbfs"],
        "onsets_per_sec": audio["onsets_per_sec"], "silences": len(audio["silences"]),
        "words": words, "speech_sec": round(speech, 1), "speech_ratio": round(speech / meta["duration"], 2),
        "words_per_min": round(60 * words / meta["duration"], 1),
        "words_per_sec_speech": round(words / speech, 2) if speech else 0,
        "first_line": tr["segments"][0]["text"] if tr and tr["segments"] else "",
        "first_line_start": tr["segments"][0]["start"] if tr and tr["segments"] else None,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--id", required=True)
    ap.add_argument("--stages", default="visual,audio,whisper,summary")
    ap.add_argument("--whisper", default="small")
    a = ap.parse_args()
    src, out = Path(a.video), OUT_ROOT / a.id
    out.mkdir(parents=True, exist_ok=True)
    stages = a.stages.split(",")
    if not (out / "meta.json").exists():
        (out / "meta.json").write_text(json.dumps(ffprobe(src), indent=1))
    meta = json.loads((out / "meta.json").read_text())
    if "visual" in stages and not (out / "shots.json").exists():
        n = stage_visual(src, out, meta)
        print(f"VISUAL {a.id}: {n} frames @ {meta['fps']:.0f} fps", flush=True)
    if "audio" in stages and not (out / "audio.json").exists():
        stage_audio(src, out)
        print(f"AUDIO {a.id}", flush=True)
    if "whisper" in stages and not (out / "transcript.json").exists():
        stage_whisper(src, out, a.whisper)
        print(f"WHISPER {a.id}", flush=True)
    if "summary" in stages and (out / "shots.json").exists() and (out / "audio.json").exists():
        stage_summary(out, meta, a.id)
        print(f"SUMMARY {a.id}", flush=True)


if __name__ == "__main__":
    main()
