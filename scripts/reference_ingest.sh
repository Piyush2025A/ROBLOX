#!/usr/bin/env bash
# Analyse every reference video in reference/videos/ (files named <video_id>.mp4|.webm|.mkv).
# Videos must be obtained through a permitted method; this script never downloads anything.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
shopt -s nullglob
files=(reference/videos/*.{mp4,webm,mkv,mov})
[ ${#files[@]} -gt 0 ] || { echo "No videos in reference/videos/"; exit 1; }
for f in "${files[@]}"; do
  id="$(basename "${f%.*}")"
  [ -f "reference/analysis/$id/summary.json" ] && { echo "skip $id (done)"; continue; }
  .venv/bin/python -m pipeline.reference.analyze "$f" --id "$id" --whisper "${WHISPER_MODEL:-small}"
done
.venv/bin/python -m pipeline.reference.aggregate
