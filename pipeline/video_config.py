"""Mandatory video settings loaded from config/video.json (single source of truth)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEO = json.loads((ROOT / "config" / "video.json").read_text())
WIDTH, HEIGHT, FPS = VIDEO["width"], VIDEO["height"], VIDEO["fps"]
