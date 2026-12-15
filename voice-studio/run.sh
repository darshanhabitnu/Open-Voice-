#!/bin/zsh
# Start Voice Studio. Needs the OpenVoice install in ~/R&D/OpenVoice.
OV="${OPENVOICE_DIR:-$HOME/R&D/OpenVoice}"
cd "$(dirname "$0")" || exit 1
[ -x "$OV/.venv/bin/python" ] || { echo "OpenVoice not found at $OV"; exit 1; }
PYTHONPATH="$HOME/R&D/ov-ko-pkgs" "$OV/.venv/bin/python" server.py
