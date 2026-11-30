#!/usr/bin/env bash
# Rebuild all character assets end to end: textures -> Blender GLBs -> public/ -> validate -> design sheets.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
.venv/bin/python -m pipeline.assets.textures
blender -b --factory-startup --python blender/scripts/build_characters.py 2>&1 | grep -E "GLB_OK|Error|Traceback"
mkdir -p public/characters && cp assets/characters/glb/*.glb public/characters/
.venv/bin/python -m pipeline.assets.validate
[ "${SHEETS:-1}" = "1" ] && .venv/bin/python -m pipeline.assets.design_sheets
