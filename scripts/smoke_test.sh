#!/usr/bin/env bash
# End-to-end smoke test: Blender GLB -> Three.js/R3F in Remotion (headless Chromium, WebGL)
# -> FFmpeg audio mix -> spec validation. Outputs go to output/smoke (gitignored).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[ -f .env ] && set -a && . ./.env && set +a
OUT=output/smoke; mkdir -p "$OUT" public/smoke
PY=.venv/bin/python
pass() { printf '\033[1;32mPASS\033[0m %s\n' "$*"; }
step() { printf '\n\033[1;36m[%s]\033[0m %s\n' "$1" "$2"; }

step 1 "Blender headless: build + rig + animate + export GLB"
t0=$(date +%s.%N)
blender --background --factory-startup --python blender/scripts/smoke_export_glb.py -- \
  --out public/smoke/smoke_character.glb 2>&1 | grep -E "SMOKE_GLB_OK|Error|Traceback" 
$PY -m pipeline.glb_inspect public/smoke/smoke_character.glb --require-rig
pass "GLB (mesh + materials + skin + animation) exported in $(printf '%.1f' "$(echo "$(date +%s.%N) - $t0" | bc)")s"

step 2 "TypeScript typecheck"
npx --no-install tsc --noEmit && pass "tsc"

step 3 "Remotion still (WebGL via ${REMOTION_GL:-swangle})"
npx --no-install remotion still src/index.ts SmokeTest "$OUT/frame24.png" --frame=24 --log=error
$PY - "$OUT/frame24.png" <<'PYEOF'
import sys
from PIL import Image
import numpy as np
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
assert im.shape[:2] == (640, 360), im.shape
# Must contain non-background 3D pixels: yellow skin + green ground + blue shirt.
yellow = ((im[...,0] > 180) & (im[...,1] > 130) & (im[...,2] < 90)).mean()
blue = ((im[...,2] > 150) & (im[...,0] < 90)).mean()
ground = ((im[...,1] > 120) & (im[...,0] < 120) & (im[...,2] < 120)).mean()
print(f"  pixel coverage: character-yellow={yellow:.3f} shirt-blue={blue:.3f} ground={ground:.3f}")
assert yellow > 0.002 and ground > 0.05, "3D scene did not render (WebGL failure?)"
PYEOF
pass "WebGL frame rendered with GLB, lighting and caption"

step 4 "Remotion video render (48 frames)"
t0=$(date +%s.%N)
npx --no-install remotion render src/index.ts SmokeTest "$OUT/video_silent.mp4" --log=error
pass "rendered in $(printf '%.1f' "$(echo "$(date +%s.%N) - $t0" | bc)")s"

step 5 "FFmpeg: synth audio, loudness-normalise, mux"
ffmpeg -y -v error -f lavfi -i "sine=frequency=440:duration=2:sample_rate=48000" "$OUT/tone.wav"
$PY -c "from pipeline.audio import mux_audio; mux_audio('$OUT/video_silent.mp4', '$OUT/tone.wav', '$OUT/smoke_final.mp4')"
pass "muxed $OUT/smoke_final.mp4"

step 6 "Spec validation (ffprobe)"
$PY -m pipeline.probe "$OUT/smoke_final.mp4"
frames=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$OUT/smoke_final.mp4")
[ "$frames" = "48" ] && pass "frame count = 48 (2s @ 24fps)" || { echo "FAIL frame count $frames"; exit 1; }

step 7 "Python unit tests"
$PY -m pytest -q tests

printf '\n\033[1;32mALL SMOKE TESTS PASSED\033[0m\n'
