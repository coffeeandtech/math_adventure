#!/usr/bin/env bash
# Starts the game. The first run sets up a private Python environment
# (in .venv) and installs pygame into it; after that it starts straight away.
#
#   ./run.sh                 play in a window
#   ./run.sh --fullscreen    play in full screen
#   ./run.sh --mute          start with the sound off
set -e
cd "$(dirname "$0")"

if ! .venv/bin/python -c "import pygame" 2>/dev/null; then
    echo "First run: setting things up (this takes a moment)..."
    python3 -m venv .venv
    .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt
fi

exec .venv/bin/python -m cat_adventure "$@"
