#!/usr/bin/env bash
# Installs the open-source toolkit the agency's agents use (see docs/TOOLKIT.md).
# Usage: scripts/setup-toolkit.sh [--no-system]   (Windows: scripts/setup-toolkit.ps1)
# - System tools via apt (Linux) or brew (macOS): OCR, PDF, media, archive, sync.
# - Python libraries into .venv-toolkit (git-ignored).
set -euo pipefail
cd "$(dirname "$0")/.."

SYSTEM_PKGS_APT="tesseract-ocr tesseract-ocr-ara ocrmypdf qpdf ghostscript poppler-utils pandoc ffmpeg imagemagick libimage-exiftool-perl p7zip-full rclone libmagic1 fonts-noto-core fonts-noto-ui-core"
SYSTEM_PKGS_BREW="tesseract tesseract-lang ocrmypdf qpdf ghostscript poppler pandoc ffmpeg imagemagick exiftool p7zip rclone libmagic"

if [[ "${1:-}" != "--no-system" ]]; then
  if command -v apt-get >/dev/null; then
    SUDO=""; [[ $(id -u) -ne 0 ]] && SUDO="sudo"
    $SUDO apt-get update -qq
    $SUDO apt-get install -y -qq $SYSTEM_PKGS_APT
  elif command -v brew >/dev/null; then
    brew install $SYSTEM_PKGS_BREW
  else
    echo "No apt or brew: install these yourself: $SYSTEM_PKGS_APT" >&2
  fi
fi

python3 -m venv .venv-toolkit
.venv-toolkit/bin/pip install -q --upgrade pip
.venv-toolkit/bin/pip install -q -r tools/requirements.txt
.venv-toolkit/bin/pip install -q -r tools/requirements-media.txt   # video, reels, graphics

# Headless Chromium for Playwright (scraping JS pages, rendering designs to PNG).
.venv-toolkit/bin/python -m playwright install chromium || echo "Playwright browser install failed: run it again later" >&2

echo "Toolkit ready. Python: .venv-toolkit/bin/python"
