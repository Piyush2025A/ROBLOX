"""Data-driven sound mix: a JSON cue sheet -> one mastered stereo WAV, then muxed onto the silent render.

Times in a cue sheet are seconds or anchors resolved against the story timeline (real voice timestamps):
  "@midnight"      start of the first word "midnight"     "@midnight#2"  second occurrence
  "@stops.e"       end of that word                       "shot:4"       start of storyboard shot 4
  any anchor may take "+0.05" / "-0.1" seconds.
Sources: a file path (repo-relative), or "synth:<name>" from pipeline.sfx_synth.

Cue fields: src, at (placement), in (offset into source, s), dur (s, default: to end of source / mix),
  until (alternative to dur, an anchor), gain_db, fade_in, fade_out (s), pitch (semitones, via rubberband),
  loop (bool), pan (-1..1), lowpass / highpass (Hz; a sheet-level 'highpass' is the default for every cue).
Beds are levelled by RMS (gain_db relative to the voice's speech RMS); one-shots by peak.
The music bed is ducked under the voice (duck_db) with a smoothed voice-activity envelope.

Usage: python -m pipeline.mix stories/<id>/audio/<cut>.json --video silent.mp4 --out final.mp4
"""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from pipeline import sfx_synth
from pipeline.video_config import VIDEO

SR = 48000
ROOT = Path(__file__).resolve().parent.parent


def decode(path, pitch=0.0):
    af = ["-af", f"rubberband=pitch={2 ** (pitch / 12):.5f}:pitchq=quality:formant=shifted"] if pitch else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), *af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


class Anchors:
    def __init__(self, timeline, fps):
        self.words, self.shots, self.fps = timeline["words"], timeline["shots"], fps

    def __call__(self, v):
        if isinstance(v, (int, float)):
            return float(v)
        m = re.fullmatch(r"(@[^#.+-]+(?:#\d+)?(?:\.e)?|shot:\d+)([+-][\d.]+)?", v)
        if not m:
            raise SystemExit(f"bad time anchor {v!r}")
        base, off = m.group(1), float(m.group(2) or 0)
        if base.startswith("shot:"):
            return self.shots[int(base[5:]) - 1]["start_f"] / self.fps + off
        wm = re.fullmatch(r"@([^#.]+)(?:#(\d+))?(\.e)?", base)
        norm = lambda t: re.sub(r"[^a-z0-9']", "", t.lower())
        hits = [w for w in self.words if norm(w["w"]) == norm(wm.group(1))]
        k = int(wm.group(2) or 1)
        if len(hits) < k:
            raise SystemExit(f"anchor {v!r}: word occurs {len(hits)} time(s)")
        return (hits[k - 1]["e"] if wm.group(3) else hits[k - 1]["s"]) + off


def rms_active(y, floor_db=-45):
    w = SR // 50
    fr = y[: len(y) // w * w].reshape(-1, w)
    r = np.sqrt((fr ** 2).mean(1))
    act = r[20 * np.log10(r + 1e-12) > floor_db + 20 * np.log10(np.abs(y).max() + 1e-12)]
    return float(np.sqrt((act ** 2).mean())) if len(act) else 1e-9


def fades(x, fi, fo):
    n = len(x)
    a, b = min(n, int(fi * SR)), min(n, int(fo * SR))
    if a:
        x[:a] *= np.linspace(0, 1, a) ** 2
    if b:
        x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


onepole = sfx_synth._onepole_lp


def build(sheet_path, out_wav):
    sheet = json.loads(Path(sheet_path).read_text())
    timeline = json.loads((ROOT / sheet["timeline"]).read_text())
    at = Anchors(timeline, timeline["fps"])
    total = sheet["duration"]
    N = int(round(total * SR))
    L, R = np.zeros(N), np.zeros(N)

    # ---- voice (reference level for everything else)
    v = sheet["voice"]
    voice = decode(ROOT / v["src"])
    cut = at(v["cut"]) if v.get("cut") is not None else total
    voice = voice[: int(cut * SR)]
    voice = fades(voice, 0, v.get("fade_out", 0.04))
    for _ in range(2 if v.get("highpass") else 0):
        voice = voice - onepole(voice, v["highpass"])
    voice_rms = rms_active(voice)
    vbuf = np.zeros(N)
    vbuf[: min(N, len(voice))] = voice[:N]
    vbuf *= 10 ** (v.get("gain_db", 0) / 20)
    L += vbuf
    R += vbuf

    # voice-activity envelope for ducking (attack 30 ms, release 250 ms)
    w = SR // 100
    act = np.repeat((np.sqrt((np.pad(vbuf, (0, -N % w)).reshape(-1, w) ** 2).mean(1)) > voice_rms * 0.12).astype(float), w)[:N]
    env = np.zeros(N)
    acc = 0.0
    att, rel = np.exp(-1 / (0.03 * SR)), np.exp(-1 / (0.25 * SR))
    for i in range(0, N, 48):                     # 1 ms steps, then hold
        c = act[i]
        acc = c + (acc - c) * (att if c > acc else rel) ** 48
        env[i:i + 48] = acc

    report = []
    for c in sheet["cues"]:
        src = c["src"]
        if src.startswith("synth:"):
            name = src[6:]
            y = sfx_synth.GENERATORS[name](**c.get("args", {})).astype(np.float64)
            if c.get("pitch"):
                with tempfile.TemporaryDirectory() as td:
                    p = Path(td) / "s.wav"
                    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(p)],
                                   input=y.astype(np.float32).tobytes(), check=True)
                    y = decode(p, c["pitch"])
        else:
            y = decode(ROOT / src, c.get("pitch", 0))
        y = y[int(c.get("in", 0) * SR):]
        start = at(c.get("at", 0))
        if "until" in c:
            dur = at(c["until"]) - start
        else:
            dur = c.get("dur", total - start)
        n = max(0, min(int(dur * SR), N - int(start * SR)))
        if c.get("loop") and len(y) < n:
            y = np.tile(y, n // len(y) + 1)
        y = y[:n].copy()
        if c.get("lowpass"):
            y = onepole(onepole(y, c["lowpass"]), c["lowpass"])
        hp = c.get("highpass", sheet.get("highpass", 0))       # keep the low end for the voice
        if hp:
            for _ in range(2):
                y = y - onepole(y, hp)
        # level: beds by active RMS relative to the voice, one-shots by peak relative to the voice peak
        if c.get("kind", "oneshot") == "bed":
            g = voice_rms / rms_active(y)
        else:
            g = np.abs(vbuf).max() / (np.abs(y).max() + 1e-12)
        y *= g * 10 ** (c.get("gain_db", 0) / 20)
        y = fades(y, c.get("fade_in", 0.005), c.get("fade_out", 0.02))
        i0 = int(start * SR)
        if c.get("duck_db"):
            y *= 10 ** (-c["duck_db"] * env[i0:i0 + len(y)] / 20)
        pan = c.get("pan", 0.0)
        gl, gr = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
        L[i0:i0 + len(y)] += y * gl
        R[i0:i0 + len(y)] += y * gr
        report.append(f"{c.get('name', src):<16} {start:6.2f}s +{len(y) / SR:5.2f}s  {c.get('gain_db', 0):+.0f} dB")

    # master: gentle end fade so the cut never clicks; loudness is set at mux time (two-pass loudnorm)
    fo = int(sheet.get("master_fade_out", 0.08) * SR)
    ramp = np.linspace(1, 0, fo)
    L[-fo:] *= ramp
    R[-fo:] *= ramp
    st = np.stack([L, R], 1)
    st /= max(1.0, np.abs(st).max() / 0.95)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", str(out_wav)], input=st.astype(np.float32).tobytes(), check=True)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("--video", required=True, help="silent render to put the mix on")
    ap.add_argument("--out", required=True)
    ap.add_argument("--wav", help="also keep the pre-master mix here")
    a = ap.parse_args()
    from pipeline.audio import mux_audio
    with tempfile.TemporaryDirectory() as td:
        wav = a.wav or str(Path(td) / "mix.wav")
        for line in build(a.sheet, wav):
            print(line)
        mux_audio(a.video, wav, a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
