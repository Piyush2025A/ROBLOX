#!/usr/bin/env bash
# Print installed tool versions (used by setup.sh and for reports).
cd "$(dirname "${BASH_SOURCE[0]}")/.."
v() { printf '%-22s %s\n' "$1" "$2"; }
v "OS" "$(. /etc/os-release && echo "$PRETTY_NAME") / $(uname -m) / $(nproc) CPU / $(free -g | awk '/Mem:/{print $2}') GB RAM"
v "Node" "$(node -v 2>/dev/null || echo missing)"
v "npm" "$(npm -v 2>/dev/null || echo missing)"
v "Python (.venv)" "$(.venv/bin/python --version 2>/dev/null | cut -d' ' -f2 || echo missing)"
v "Blender" "$(blender --version 2>/dev/null | head -1 | cut -d' ' -f2- || echo missing)"
v "FFmpeg" "$(ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3 || echo missing)"
for p in remotion @remotion/three @react-three/fiber three react typescript; do
  v "$p" "$(node -p "require('./node_modules/$p/package.json').version" 2>/dev/null || echo missing)"
done
for p in numpy opencv-python-headless scenedetect yt-dlp faster-whisper elevenlabs; do
  v "$p" "$(.venv/bin/python -m pip show "$p" 2>/dev/null | awk '/^Version/{print $2}' || echo missing)"
done
if command -v nvidia-smi >/dev/null 2>&1; then
  v "GPU" "$(nvidia-smi --query-gpu=name,driver_version --format=csv,noheader | head -1)"
else
  v "GPU" "none (no nvidia-smi, $( [ -e /dev/dri ] && echo '/dev/dri present' || echo 'no /dev/dri'))"
fi
