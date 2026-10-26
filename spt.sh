#!/usr/bin/env bash
# SPT - Spotify CLI Downloader Launcher
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Virtual environment not found. Setting it up now..."
    bash "$SCRIPT_DIR/setup.sh"
fi

# Run SPT using the virtual environment python
exec "$VENV_DIR/bin/python" -m spt "$@"
