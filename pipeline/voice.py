"""Narration post-processing + word alignment (FFmpeg + faster-whisper).

The raw TTS take is conformed to the channel pace measured in the reference analysis
(docs/reference/metrics.md: ~264 wpm, first word at 0.0 s, no dead air):
  1. decode to mono 48 kHz;
  2. tighten pauses: every silence longer than `max_gap` is cut down to `max_gap` (short crossfades, no clicks);
  3. time-stretch with FFmpeg rubberband (pitch + formants preserved) by `tempo`;
  4. align: faster-whisper word timestamps on the processed file, mapped 1:1 onto the script words
     (script spelling/punctuation wins; whisper only provides the times).

Usage:
  python -m pipeline.voice in.mp3 out.wav --tempo 1.3 --max-gap 0.12 \
      --script "If your dog stops barking ..." --words words.json
"""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SR = 48000


def _decode(path: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _encode(y: np.ndarray, path: str, af: str | None = None) -> None:
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-"]
    if af:
        cmd += ["-af", af]
    subprocess.run(cmd + ["-c:a", "pcm_s16le", path], input=y.astype(np.float32).tobytes(), check=True)


def silences(y: np.ndarray, thresh_db: float = -40.0, min_len: float = 0.08, win: float = 0.01):
    """[(start_s, end_s)] of regions whose 10 ms RMS stays under thresh_db for at least min_len."""
    n = int(win * SR)
    frames = y[: len(y) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-9)
    quiet = db < thresh_db
    out, start = [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * win >= min_len:
                out.append((start * win, i * win))
            start = None
    return out


def tighten(y: np.ndarray, max_gap: float, lead: float = 0.0, tail: float = 0.15) -> np.ndarray:
    """Cap every pause at max_gap; trim leading silence to `lead` and trailing to `tail`."""
    sil = silences(y)
    keep, cur = [], 0
    for s, e in sil:
        si, ei = int(s * SR), int(e * SR)
        if si == 0:                                  # leading silence
            cur = max(0, ei - int(lead * SR))
            continue
        if ei >= len(y) - SR // 100:                 # trailing silence
            keep.append((cur, min(len(y), si + int(tail * SR))))
            cur = len(y)
            break
        if e - s > max_gap:
            half = int(max_gap * SR / 2)
            keep.append((cur, si + half))
            cur = ei - half
    if cur < len(y):
        keep.append((cur, len(y)))
    fade = int(0.006 * SR)
    parts = []
    for a, b in keep:
        p = y[a:b].copy()
        if len(p) > 2 * fade:
            p[:fade] *= np.linspace(0, 1, fade)
            p[-fade:] *= np.linspace(1, 0, fade)
        parts.append(p)
    return np.concatenate(parts)


def align(wav: str, script: str, model_size: str = "small"):
    """Whisper word times mapped onto the script's words (counts must match)."""
    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=4)
    segs, _ = model.transcribe(wav, word_timestamps=True, language="en", initial_prompt=script)
    heard = [w for s in segs for w in (s.words or [])]
    words = script.split()
    norm = lambda t: re.sub(r"[^a-z0-9']", "", t.lower())
    if len(heard) != len(words) or any(norm(h.word) != norm(w) for h, w in zip(heard, words)):
        got = " ".join(h.word.strip() for h in heard)
        raise SystemExit(f"alignment mismatch:\n script: {script}\n  heard: {got}")
    return [{"w": w, "s": round(h.start, 3), "e": round(h.end, 3), "p": round(h.probability, 2)} for w, h in zip(words, heard)]


def process(src: str, out: str, tempo: float, max_gap: float) -> float:
    y = tighten(_decode(src), max_gap)
    with tempfile.TemporaryDirectory() as td:
        tmp = str(Path(td) / "tight.wav")
        _encode(y, tmp)
        af = f"rubberband=tempo={tempo}:pitchq=quality:formant=preserved:transients=crisp" if tempo != 1 else "anull"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af, "-ar", str(SR), "-ac", "1",
                        "-c:a", "pcm_s16le", out], check=True)
    return len(_decode(out)) / SR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--tempo", type=float, default=1.0)
    ap.add_argument("--max-gap", type=float, default=0.12)
    ap.add_argument("--script", help="exact narration text of the take (for alignment)")
    ap.add_argument("--words", help="write aligned words JSON here")
    a = ap.parse_args()
    dur = process(a.src, a.out, a.tempo, a.max_gap)
    print(f"processed: {a.out} ({dur:.2f} s)")
    if a.script and a.words:
        words = align(a.out, a.script)
        Path(a.words).write_text(json.dumps(words, indent=1))
        n = len(words)
        print(f"aligned {n} words, {words[0]['s']:.2f}–{words[-1]['e']:.2f} s, "
              f"{60 * n / (words[-1]['e'] - words[0]['s']):.0f} wpm")


if __name__ == "__main__":
    main()
