#!/usr/bin/env bash
# Rebuild environment assets: textures -> Blender GLBs -> public/ (engine) ; then render the opening test frames.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
.venv/bin/python -m pipeline.assets.env_textures
blender -b --factory-startup --python blender/scripts/build_environments.py 2>&1 | grep -E "GLB_OK|Error|Traceback"
mkdir -p public/env public/tex && cp assets/environments/glb/*.glb public/env/ && cp assets/textures/env_*.png public/tex/
python3 -c "import json;print(json.dumps([{'id':f's{i+1}_f{fr}','composition':'Story001Opening','frame':fr} for i,fr in enumerate([12,31,45,70,98,128])]))" > output/shots_jobs.json
FORCE=1 node scripts/render_stills.mjs output/shots_jobs.json output/shots
