from pipeline.video_config import FPS, HEIGHT, VIDEO, WIDTH


def test_mandatory_settings():
    assert (WIDTH, HEIGHT, FPS) == (360, 640, 24)
    assert VIDEO["aspectRatio"] == "9:16"
    assert WIDTH * 16 == HEIGHT * 9


def test_python_deps_import():
    import cv2, faster_whisper, scenedetect, yt_dlp, numpy  # noqa: F401
