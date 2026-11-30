#!/usr/bin/env bash
# Rendering benchmark: Remotion+Three.js (240 frames, 360x640@24) across WebGL backends and
# concurrency levels, plus Blender headless export timing and GPU detection.
# Usage: bash scripts/benchmark.sh  [GLS="swangle angle" CONCS="1 2 4"]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[ -f .env ] && set -a && . ./.env && set +a
OUT=output/bench; mkdir -p "$OUT"
# CPU-only hosts: only swangle works. On GPU hosts try GLS="swangle angle egl vulkan".
GLS="${GLS:-swangle}"
CONCS="${CONCS:-1 2 4}"
FRAMES=240
REPORT="$OUT/benchmark.md"

now() { date +%s.%N; }
el() { echo "$(now) - $1" | bc; }

[ -f public/smoke/smoke_character.glb ] || blender -b --factory-startup \
  --python blender/scripts/smoke_export_glb.py -- --out public/smoke/smoke_character.glb >/dev/null

{
echo "# Render benchmark ($(date -u +%F' '%H:%MZ))"
echo; echo '```'; bash scripts/versions.sh; echo '```'
echo; echo "## GPU detection"
echo '```'
echo "nvidia-smi: $(command -v nvidia-smi >/dev/null && nvidia-smi -L || echo 'not found')"
echo "/dev/dri:   $(ls /dev/dri 2>/dev/null | tr '\n' ' ' || true)"
blender -b --factory-startup --python-expr "
import bpy
p = bpy.context.preferences.addons['cycles'].preferences
for t in ('CUDA','OPTIX','HIP','ONEAPI'):
    try:
        p.compute_device_type = t; p.refresh_devices()
        print('Blender Cycles', t, [d.name for d in p.devices if d.type != 'CPU'] or 'none')
    except TypeError: print('Blender Cycles', t, 'unsupported')
" 2>/dev/null | grep "Blender Cycles" || true
echo '```'

echo; echo "## Blender headless (build + rig + GLB export)"
t0=$(now); blender -b --factory-startup --python blender/scripts/smoke_export_glb.py -- --out "$OUT/b.glb" >/dev/null 2>&1
echo "- $(printf '%.2f' "$(el "$t0")") s (includes ~0.5 s Blender startup)"

echo; echo "## Remotion + Three.js render: $FRAMES frames (10 s of video)"
echo; echo "| WebGL backend | concurrency | wall time (s) | render fps | realtime factor |"
echo "|---|---|---|---|---|"
} | tee "$REPORT"

for gl in $GLS; do
  for c in $CONCS; do
    t0=$(now)
    if npx --no-install remotion render src/index.ts Benchmark "$OUT/bench_${gl}_c${c}.mp4" \
         --gl="$gl" --concurrency="$c" --log=error >"$OUT/log_${gl}_c${c}.txt" 2>&1; then
      t=$(el "$t0")
      fps=$(echo "scale=2; $FRAMES / $t" | bc)
      rt=$(echo "scale=2; $fps / 24" | bc)
      printf '| %s | %s | %.1f | %s | %sx |\n' "$gl" "$c" "$t" "$fps" "$rt" | tee -a "$REPORT"
    else
      echo "| $gl | $c | FAILED (see $OUT/log_${gl}_c${c}.txt) | - | - |" | tee -a "$REPORT"
    fi
  done
done

echo; echo "Report: $REPORT"
