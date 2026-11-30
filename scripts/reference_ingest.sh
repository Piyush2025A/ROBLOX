#!/usr/bin/env bash
# Resumable batch analysis of reference/videos/*.mp4 (permitted sources only; never downloads).
# Stage 1 (visual+audio+summary) runs PAR videos in parallel; stage 2 runs Whisper serially.
# Re-running skips finished stages. Progress: reference/analysis/progress.log
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PAR="${PAR:-2}"; LOG=reference/analysis/progress.log; mkdir -p reference/analysis
ls reference/videos/*.mp4 | xargs -P "$PAR" -I{} sh -c \
  'id=$(basename {} .mp4); .venv/bin/python -W ignore -m pipeline.reference.analyze {} --id="$id" --stages visual,audio,summary >> '"$LOG"' 2>&1 || echo "FAILED $id" >> '"$LOG"
for f in reference/videos/*.mp4; do
  id=$(basename "$f" .mp4)
  .venv/bin/python -W ignore -m pipeline.reference.analyze "$f" --id="$id" --stages whisper,summary --whisper "${WHISPER_MODEL:-small}" >> "$LOG" 2>&1 || echo "FAILED whisper $id" >> "$LOG"
done
.venv/bin/python -m pipeline.reference.aggregate >> "$LOG" 2>&1
echo "ALL_DONE" >> "$LOG"
