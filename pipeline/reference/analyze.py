"""Per-video reference analysis (automated pass over ALL frames).

Input : a local video file obtained through a permitted method (see docs/reference/README.md).
Output: reference/analysis/<id>/  (gitignored)
  meta.json          ffprobe metadata (native fps, resolution, duration, codecs)
  frames/%06d.jpg    every frame at native FPS (optional --no-frames to skip writing)
  frames.csv         per-frame metrics: luma, saturation, colourfulness, diff-to-prev,
                     optical-flow magnitude / divergence (zoom) / mean dx,dy (pan), cut flag
  shots.json         shot list (PySceneDetect ContentDetector) with timestamps + camera-move label
  palette.json       dominant colours (k-means over sampled frames)
  audio.json         loudness (EBU R128), silences, onset/SFX density
  transcript.json    Whisper word-level transcript (dialogue / caption timing)
  contact_shots.jpg  first frame of each shot, labelled with timestamps
  contact_grid.jpg   uniform 1 frame/sec grid
  summary.json       roll-up used by aggregate.py

Usage: python -m pipeline.reference.analyze <video> --id <video_id> [--whisper small] [--no-frames]
"""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = ROOT / "reference" / "analysis"


def sh(cmd: list[str]) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def ffprobe(path: Path) -> dict:
    info = json.loads(sh(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)]))
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["r_frame_rate"].split("/"))
    return {
        "width": v["width"], "height": v["height"], "fps": num / den, "fps_raw": v["r_frame_rate"],
        "duration": float(info["format"]["duration"]), "vcodec": v["codec_name"],
        "nb_frames": int(v.get("nb_frames", 0) or 0),
        "acodec": a["codec_name"] if a else None, "sample_rate": int(a["sample_rate"]) if a else None,
        "bit_rate": int(info["format"].get("bit_rate", 0)),
    }


def ts(sec: float) -> str:
    return f"{int(sec // 60):02d}:{sec % 60:05.2f}"


def frame_metrics(path: Path, out_dir: Path, write_frames: bool, fps: float):
    """Single pass over every decoded frame at native FPS."""
    cap = cv2.VideoCapture(str(path))
    frames_dir = out_dir / "frames"
    if write_frames:
        frames_dir.mkdir(parents=True, exist_ok=True)
    rows, prev_small, idx = [], None, 0
    samples = []  # for palette + grid (1 per second)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if write_frames:
            cv2.imwrite(str(frames_dir / f"{idx:06d}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        small = cv2.resize(frame, (180, 320), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        b, g, r = [c.astype(np.float32) for c in cv2.split(small)]
        rg, yb = r - g, 0.5 * (r + g) - b
        colourfulness = float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean()))
        row = {
            "frame": idx, "t": round(idx / fps, 4), "luma": round(float(gray.mean()), 2),
            "contrast": round(float(gray.std()), 2), "sat": round(float(hsv[..., 1].mean()), 2),
            "colourfulness": round(colourfulness, 2), "diff": 0.0, "flow_mag": 0.0,
            "flow_dx": 0.0, "flow_dy": 0.0, "flow_div": 0.0,
        }
        if prev_small is not None:
            row["diff"] = round(float(cv2.absdiff(gray, prev_small).mean()), 3)
            flow = cv2.calcOpticalFlowFarneback(prev_small, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            fx, fy = flow[..., 0], flow[..., 1]
            h, w = gray.shape
            ys, xs = np.mgrid[0:h, 0:w]
            rx, ry = xs - w / 2, ys - h / 2
            norm = np.hypot(rx, ry) + 1e-6
            row["flow_mag"] = round(float(np.hypot(fx, fy).mean()), 3)
            row["flow_dx"] = round(float(np.median(fx)), 3)
            row["flow_dy"] = round(float(np.median(fy)), 3)
            # radial component: >0 = expanding (zoom in / dolly in), <0 = zoom out
            row["flow_div"] = round(float(((fx * rx + fy * ry) / norm).mean()), 3)
        if idx % max(1, round(fps)) == 0:
            samples.append((idx, frame.copy()))
        rows.append(row)
        prev_small = gray
        idx += 1
    cap.release()
    return rows, samples


def detect_shots(path: Path, fps: float, n_frames: int) -> list[dict]:
    from scenedetect import ContentDetector, detect
    scenes = detect(str(path), ContentDetector(threshold=27.0, min_scene_len=3))
    if not scenes:
        return [{"start_frame": 0, "end_frame": n_frames - 1}]
    return [{"start_frame": s.get_frames(), "end_frame": e.get_frames() - 1} for s, e in scenes]


def label_camera(rows: list[dict]) -> str:
    """Heuristic camera-move label from optical flow over a shot."""
    if len(rows) < 3:
        return "static"
    dx = np.mean([r["flow_dx"] for r in rows[1:]])
    dy = np.mean([r["flow_dy"] for r in rows[1:]])
    div = np.mean([r["flow_div"] for r in rows[1:]])
    mag = np.mean([r["flow_mag"] for r in rows[1:]])
    if mag < 0.15:
        return "static"
    if abs(div) > 0.12 and abs(div) > 0.6 * max(abs(dx), abs(dy)):
        return "zoom-in/push" if div > 0 else "zoom-out/pull"
    if abs(dx) > 0.25 and abs(dx) >= abs(dy):
        return "pan/track-" + ("left" if dx > 0 else "right")
    if abs(dy) > 0.25:
        return "tilt/crane-" + ("up" if dy > 0 else "down")
    return "subject-motion/handheld"


def palette(samples, k=8) -> list[dict]:
    px = np.concatenate([cv2.resize(f, (45, 80)).reshape(-1, 3) for _, f in samples]).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, labels, centers = cv2.kmeans(px, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=k) / len(labels)
    out = [{"hex": "#%02x%02x%02x" % tuple(int(c) for c in centers[i][::-1]), "share": round(float(counts[i]), 3)}
           for i in range(k)]
    return sorted(out, key=lambda d: -d["share"])


def audio_analysis(path: Path) -> dict:
    if not json.loads(sh(["ffprobe", "-v", "error", "-select_streams", "a", "-show_streams", "-of", "json", str(path)]))["streams"]:
        return {"has_audio": False}
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summ = r[r.rfind("Summary:"):]
    grab = lambda pat: float(m.group(1)) if (m := re.search(pat, summ)) else None
    r2 = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "silencedetect=n=-40dB:d=0.25", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r2)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r2)]
    # Onset density from a 16 kHz mono decode (spectral-flux peaks ~= hits / SFX / syllables)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, dtype=np.float32)
    hop, win = 256, 1024
    onsets = []
    if len(y) > win:
        frames = np.lib.stride_tricks.sliding_window_view(y, win)[::hop] * np.hanning(win)
        spec = np.abs(np.fft.rfft(frames, axis=1))
        flux = np.maximum(0, np.diff(np.log1p(spec), axis=0)).sum(axis=1)
        thr = np.median(flux) + 2.5 * flux.std()
        peaks = np.where((flux[1:-1] > thr) & (flux[1:-1] >= flux[:-2]) & (flux[1:-1] >= flux[2:]))[0] + 1
        onsets = [round(float(p * hop / 16000), 3) for p in peaks]
    dur = len(y) / 16000 if len(y) else 0
    return {
        "has_audio": True,
        "integrated_lufs": grab(r"I:\s+(-?[\d.]+) LUFS"), "lra": grab(r"LRA:\s+(-?[\d.]+) LU"),
        "true_peak_dbfs": grab(r"Peak:\s+(-?[\d.]+) dBFS"),
        "silences": [{"start": s, "end": e} for s, e in zip(starts, ends)],
        "onsets": onsets, "onsets_per_sec": round(len(onsets) / dur, 2) if dur else 0,
    }


def transcribe(path: Path, model_size: str) -> dict:
    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segs, info = model.transcribe(str(path), word_timestamps=True, vad_filter=False)
    segments = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                 "words": [{"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2)} for w in (s.words or [])]}
                for s in segs]
    words = sum(len(s["words"]) for s in segments)
    speech = sum(s["end"] - s["start"] for s in segments)
    return {"language": info.language, "segments": segments, "word_count": words,
            "words_per_sec_speech": round(words / speech, 2) if speech else 0}


def contact_sheet(images: list[tuple[str, np.ndarray]], out: Path, cols: int, tile_w=180):
    if not images:
        return
    h0, w0 = images[0][1].shape[:2]
    tile_h = int(tile_w * h0 / w0)
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile_w, rows * (tile_h + 16)), "black")
    d = ImageDraw.Draw(sheet)
    for i, (label, img) in enumerate(images):
        x, y = (i % cols) * tile_w, (i // cols) * (tile_h + 16)
        sheet.paste(Image.fromarray(cv2.cvtColor(cv2.resize(img, (tile_w, tile_h)), cv2.COLOR_BGR2RGB)), (x, y + 16))
        d.text((x + 3, y + 2), label, fill="white")
    sheet.save(out, quality=88)


def read_frame(path: Path, idx: int):
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--id", required=True)
    ap.add_argument("--whisper", default="small", help="faster-whisper model size, or 'none'")
    ap.add_argument("--no-frames", action="store_true", help="analyse every frame but don't write JPEGs")
    a = ap.parse_args()
    src = Path(a.video)
    out = OUT_ROOT / a.id
    out.mkdir(parents=True, exist_ok=True)

    meta = ffprobe(src)
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    rows, samples = frame_metrics(src, out, not a.no_frames, meta["fps"])
    shots = detect_shots(src, meta["fps"], len(rows))
    cut_frames = {s["start_frame"] for s in shots[1:]}
    for r in rows:
        r["cut"] = int(r["frame"] in cut_frames)
    with open(out / "frames.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    for i, s in enumerate(shots):
        seg = rows[s["start_frame"]: s["end_frame"] + 1]
        s.update({
            "index": i, "start": round(s["start_frame"] / meta["fps"], 3),
            "end": round((s["end_frame"] + 1) / meta["fps"], 3),
            "duration": round((s["end_frame"] - s["start_frame"] + 1) / meta["fps"], 3),
            "camera": label_camera(seg),
            "mean_luma": round(float(np.mean([r["luma"] for r in seg])), 1) if seg else None,
        })
    (out / "shots.json").write_text(json.dumps(shots, indent=2))

    pal = palette(samples)
    (out / "palette.json").write_text(json.dumps(pal, indent=2))
    audio = audio_analysis(src)
    (out / "audio.json").write_text(json.dumps(audio, indent=2))
    transcript = transcribe(src, a.whisper) if a.whisper != "none" and audio.get("has_audio") else None
    if transcript:
        (out / "transcript.json").write_text(json.dumps(transcript, indent=2))

    shot_imgs = [(f"#{s['index']} {ts(s['start'])} {s['camera'][:12]}", read_frame(src, s["start_frame"])) for s in shots]
    contact_sheet([x for x in shot_imgs if x[1] is not None], out / "contact_shots.jpg", cols=6)
    contact_sheet([(f"{ts(i / meta['fps'])}", f) for i, f in samples], out / "contact_grid.jpg", cols=8, tile_w=120)

    durs = [s["duration"] for s in shots]
    cams = {}
    for s in shots:
        cams[s["camera"]] = cams.get(s["camera"], 0) + 1
    summary = {
        "id": a.id, "frames_analyzed": len(rows), "native_fps": meta["fps"],
        "resolution": f"{meta['width']}x{meta['height']}", "duration": meta["duration"],
        "shots": len(shots), "avg_shot_sec": round(float(np.mean(durs)), 2),
        "median_shot_sec": round(float(np.median(durs)), 2), "cuts_per_min": round(60 * (len(shots) - 1) / meta["duration"], 1),
        "first_cut_sec": shots[1]["start"] if len(shots) > 1 else None, "camera_moves": cams,
        "mean_luma": round(float(np.mean([r["luma"] for r in rows])), 1),
        "mean_sat": round(float(np.mean([r["sat"] for r in rows])), 1),
        "mean_colourfulness": round(float(np.mean([r["colourfulness"] for r in rows])), 1),
        "mean_motion": round(float(np.mean([r["flow_mag"] for r in rows])), 3),
        "palette": pal[:5], "lufs": audio.get("integrated_lufs"), "onsets_per_sec": audio.get("onsets_per_sec"),
        "silence_count": len(audio.get("silences", [])),
        "words": transcript["word_count"] if transcript else 0,
        "words_per_sec": transcript["words_per_sec_speech"] if transcript else 0,
        "first_words": " ".join(s["text"] for s in transcript["segments"][:2]) if transcript else "",
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"ANALYZED {a.id}: {len(rows)} frames @ {meta['fps']:.3f} fps, {len(shots)} shots -> {out}")


if __name__ == "__main__":
    main()
