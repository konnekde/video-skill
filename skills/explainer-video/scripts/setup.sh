#!/usr/bin/env bash
# Creates the Python environment for the skill. Safe to run again.
# Location: $EXPLAINER_VIDEO_HOME (default ~/.cache/explainer-video). Needs ~8 GB, plus ~9 GB for the two voice models on first use.
set -euo pipefail
HOME_DIR="${EXPLAINER_VIDEO_HOME:-$HOME/.cache/explainer-video}"
VENV="$HOME_DIR/venv"
mkdir -p "$HOME_DIR"

UV="$(command -v uv || true)"
if [ -z "$UV" ]; then
  UV="$HOME_DIR/uv/bin/uv"
  [ -x "$UV" ] || { python3 -m venv "$HOME_DIR/uv"; "$HOME_DIR/uv/bin/pip" install --quiet uv; }
fi

# qwen-tts does not support the newest Python releases, so pin 3.12 regardless of the system version.
[ -x "$VENV/bin/python" ] || "$UV" venv --quiet --python 3.12 "$VENV"
"$UV" pip install --quiet --python "$VENV/bin/python" \
  qwen-tts soundfile faster-whisper imageio-ffmpeg numpy pillow playwright

# Skip the browser download when the caller already points to a Chromium.
[ -n "${CHROMIUM:-}" ] || "$VENV/bin/python" -m playwright install --only-shell chromium

"$VENV/bin/python" - <<'PY'
import torch
gpu = torch.cuda.is_available()
print("GPU:", torch.cuda.get_device_name(0) if gpu else "none found - speech works but is many times slower")
PY
echo "Python: $VENV/bin/python"
