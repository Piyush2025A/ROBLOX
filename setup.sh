#!/usr/bin/env bash
# Reproducible, idempotent setup for the Roblox Shorts pipeline (Ubuntu 22.04/24.04, x86_64).
#   bash setup.sh            # full setup
#   SKIP_APT=1 bash setup.sh # skip system packages (already installed)
# Safe to re-run. Installs: system libs for headless Chromium/WebGL + Blender, FFmpeg,
# Blender (pinned, checksum-verified), Python venv (.venv), Node deps, Remotion headless browser.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BLENDER_VERSION="${BLENDER_VERSION:-4.5.17}"          # Blender 4.5 LTS
BLENDER_SHA256="${BLENDER_SHA256:-b7d09d1aa7c346fed1e56390e815dbf1589d47324734fbad9e2007fe75ca0b8d}"
BLENDER_DIR="${BLENDER_DIR:-/opt/blender}"
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"

log() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }

# ---------------------------------------------------------------- system packages
if [ "${SKIP_APT:-0}" != "1" ]; then
  log "System packages (FFmpeg, headless Chromium/WebGL libs, Blender runtime libs)"
  export DEBIAN_FRONTEND=noninteractive
  $SUDO apt-get update -qq || echo "WARN: apt-get update had errors (unreachable third-party repo?); continuing"
  # libasound2 was renamed libasound2t64 on Ubuntu 24.04
  ASOUND=libasound2t64; apt-cache show "$ASOUND" >/dev/null 2>&1 || ASOUND=libasound2
  $SUDO apt-get install -y -qq --no-install-recommends \
    ffmpeg xz-utils curl ca-certificates fonts-liberation fonts-noto-color-emoji \
    libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libgbm1 "$ASOUND" libxrandr2 \
    libxkbcommon0 libxfixes3 libxcomposite1 libxdamage1 libpango-1.0-0 libcairo2 libcups2 \
    libdrm2 libegl1 libgl1 libgles2 libxshmfence1 libvulkan1 mesa-vulkan-drivers \
    libxi6 libxxf86vm1 libxrender1 libsm6 libice6 libx11-6 libxext6 libxkbcommon-x11-0 \
    python3-venv
fi

# ---------------------------------------------------------------- Blender (headless)
if [ ! -x "$BLENDER_DIR/blender" ] || ! "$BLENDER_DIR/blender" --version 2>/dev/null | grep -q "Blender $BLENDER_VERSION"; then
  log "Blender $BLENDER_VERSION -> $BLENDER_DIR"
  MAJOR_MINOR="${BLENDER_VERSION%.*}"
  TARBALL="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
  TMP="$(mktemp -d)"
  curl -fSL --retry 4 -o "$TMP/$TARBALL" "https://download.blender.org/release/Blender${MAJOR_MINOR}/${TARBALL}"
  echo "${BLENDER_SHA256}  $TMP/$TARBALL" | sha256sum -c -
  $SUDO rm -rf "$BLENDER_DIR"; $SUDO mkdir -p "$BLENDER_DIR"
  $SUDO tar -xJf "$TMP/$TARBALL" -C "$BLENDER_DIR" --strip-components=1
  rm -rf "$TMP"
fi
$SUDO ln -sf "$BLENDER_DIR/blender" /usr/local/bin/blender

# ---------------------------------------------------------------- Python
log "Python venv (.venv) + pipeline/requirements.txt"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r pipeline/requirements.txt

# ---------------------------------------------------------------- Node / Remotion
log "Node dependencies (npm ci)"
command -v node >/dev/null || { echo "ERROR: Node.js >= 20 required"; exit 1; }
if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi

log "Remotion headless browser"
if [ -n "${REMOTION_BROWSER_EXECUTABLE:-}" ]; then
  echo "Using REMOTION_BROWSER_EXECUTABLE=$REMOTION_BROWSER_EXECUTABLE"
else
  npx --no-install remotion browser ensure
fi

# ---------------------------------------------------------------- local dirs / env
mkdir -p output public/smoke assets
[ -f .env ] || cp .env.example .env

log "Versions"
bash scripts/versions.sh
log "Setup complete. Run: bash scripts/smoke_test.sh"
