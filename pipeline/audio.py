"""FFmpeg audio helpers: loudness-normalised mix of narration/music/sfx onto a rendered video."""
import subprocess

from pipeline.video_config import VIDEO


def mux_audio(video_in: str, audio_in: str, out: str) -> None:
    """Normalise audio to the target LUFS and mux with the (stream-copied) video."""
    lufs = VIDEO["loudnessTargetLUFS"]
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", video_in, "-i", audio_in,
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
            "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11",
            "-c:a", VIDEO["audioCodec"], "-b:a", VIDEO["audioBitrate"], "-ar", str(VIDEO["audioSampleRate"]),
            "-shortest", "-movflags", "+faststart", out,
        ],
        check=True,
    )
