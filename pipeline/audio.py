"""FFmpeg audio helpers: loudness-normalised mux of a mixed soundtrack onto a rendered (silent) video."""
import json
import re
import subprocess

from pipeline.video_config import VIDEO

TP, LRA = -1.5, 11


def measure_loudness(audio_in: str) -> dict:
    """First loudnorm pass: integrated loudness, true peak, LRA and threshold of the input."""
    lufs = VIDEO["loudnessTargetLUFS"]
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", audio_in, "-af",
                          f"loudnorm=I={lufs}:TP={TP}:LRA={LRA}:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    return json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S).group(0))


def mux_audio(video_in: str, audio_in: str, out: str) -> None:
    """Two-pass (linear) loudnorm to the target LUFS / -1.5 dBTP, AAC, muxed with the stream-copied video."""
    lufs = VIDEO["loudnessTargetLUFS"]
    m = measure_loudness(audio_in)
    af = (f"loudnorm=I={lufs}:TP={TP}:LRA={LRA}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", video_in, "-i", audio_in,
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", af,
            "-c:a", VIDEO["audioCodec"], "-b:a", VIDEO["audioBitrate"], "-ar", str(VIDEO["audioSampleRate"]),
            "-shortest", "-movflags", "+faststart", out,
        ],
        check=True,
    )
