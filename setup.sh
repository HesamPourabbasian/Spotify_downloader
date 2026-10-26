#!/usr/bin/env bash
# SPT Setup Script
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

echo "=== Setting up SPT (Spotify CLI Downloader) ==="

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment in $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
fi

echo "Upgrading pip..."
"$VENV_DIR/bin/pip" install --upgrade pip

echo "Installing requirements..."
"$VENV_DIR/bin/pip" install -r "$SCRIPT_DIR/requirements.txt"

echo "Ensuring Deno is installed for YouTube audio signature deciphering..."
"$VENV_DIR/bin/spotdl" --download-deno || true

echo "=== Setup complete! ==="
echo "You can now run:"
echo "  $SCRIPT_DIR/spt.sh <spotify-link>"
echo "Or link it to your PATH:"
echo "  ln -sf $SCRIPT_DIR/spt.sh /usr/local/bin/spt"
