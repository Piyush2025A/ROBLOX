"""ffprobe helpers + validation that a file meets the mandatory spec (360x640, 24fps, 9:16)."""
import json
import subprocess
import sys
from fractions import Fraction

from pipeline.video_config import FPS, HEIGHT, VIDEO, WIDTH


def probe(path: str) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(out)


def validate(path: str, require_audio: bool = True) -> list[str]:
    """Return a list of spec violations (empty list == compliant)."""
    info = probe(path)
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    errs = []
    if not v:
        return ["no video stream"]
    v = v[0]
    if (v["width"], v["height"]) != (WIDTH, HEIGHT):
        errs.append(f"resolution {v['width']}x{v['height']} != {WIDTH}x{HEIGHT}")
    if Fraction(v["r_frame_rate"]) != FPS:
        errs.append(f"fps {v['r_frame_rate']} != {FPS}")
    if v.get("pix_fmt") != VIDEO["pixelFormat"]:
        errs.append(f"pix_fmt {v.get('pix_fmt')} != {VIDEO['pixelFormat']}")
    if v.get("codec_name") != VIDEO["videoCodec"]:
        errs.append(f"codec {v.get('codec_name')} != {VIDEO['videoCodec']}")
    if require_audio:
        if not a:
            errs.append("no audio stream")
        elif a[0].get("codec_name") != VIDEO["audioCodec"]:
            errs.append(f"audio codec {a[0].get('codec_name')} != {VIDEO['audioCodec']}")
    return errs


if __name__ == "__main__":
    path = sys.argv[1]
    errs = validate(path, require_audio="--no-audio" not in sys.argv)
    if errs:
        print("SPEC_FAIL", path, *errs, sep="\n  ")
        sys.exit(1)
    print(f"SPEC_OK {path} ({WIDTH}x{HEIGHT} @ {FPS}fps)")
