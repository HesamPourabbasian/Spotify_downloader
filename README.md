# SPT - Spotify CLI Downloader

A modern, fast, and feature-packed Command Line Interface (CLI) application in Python that downloads Spotify **tracks**, **albums**, **playlists**, and **artists**, embeds full ID3 metadata and high-resolution album art, and saves them directly to:

```
~/Downloads/SPT downloader
```

---

## ⚡ Speed & Engines Comparison

SPT features a **Dual-Engine Architecture** giving you the ultimate flexibility between zero-configuration downloads and ultra-fast direct CDN streaming:

| Engine | Speed Per Track | Quality | Authentication Needed? | Under the Hood |
|---|---|---|---|---|
| **Deezer CDN Engine** ⚡ | **~1 - 2 seconds** | Direct 320k MP3 / FLAC | Yes (Free Deezer ARL cookie) | Direct HTTP stream from Deezer's Akamai CDNs. No transcoding, no bot challenges. |
| **spotDL Engine** (Default) | ~15 - 45 seconds | Transcoded 320k MP3 | None (or YouTube cookies) | Searches YouTube Music, deciphers signatures, transcodes with FFmpeg, multi-threaded parallel downloads (`--threads 8`). |

---

## 🏎️ How to Use the Ultra-Fast Deezer Engine

Deezer stores original studio audio files directly on global CDNs. Because it doesn't have YouTube's throttling or video transcoding, songs download in **1 to 2 seconds**.

### How to get your Deezer ARL token (takes 30 seconds):
1. Create or log in to a free account on [deezer.com](https://www.deezer.com).
2. Open your browser's Developer Tools (`F12` or `Cmd + Option + I` on Mac).
3. Go to the **Application** (or **Storage**) tab -> **Cookies** -> `https://www.deezer.com`.
4. Copy the value of the **`arl`** cookie (a ~192 character alphanumeric string).

### Save your ARL once:
```bash
./spt.sh --set-arl YOUR_ARL_TOKEN
```

From now on, whenever you run `spt <spotify-url>`, it will automatically use the ultra-fast Deezer engine!

The direct Deezer engine currently handles track links. Album, playlist, and artist links automatically use spotDL.

Or pass it temporarily for a single download:
```bash
./spt.sh --engine deezer --arl YOUR_ARL_TOKEN https://open.spotify.com/track/...
```

---

## 🚀 Quick Start

### 1. Installation & Setup

Clone or navigate into the `spt` project folder:

```bash
cd /Users/hesampourabbasain/Documents/projects/Python/apps/spt
```

Run the automated setup script (creates virtual environment and installs dependencies):

```bash
./setup.sh
```

### 2. (Optional) Make `spt` Globally Available in Your Terminal

To run `spt` from any directory in your terminal, create a symlink:

```bash
sudo ln -sf "$(pwd)/spt.sh" /usr/local/bin/spt
```

Now you can simply type `spt` anywhere in your terminal!

---

## 💻 Usage & Examples

### Basic Usage

Download a single song:
```bash
./spt.sh https://open.spotify.com/track/0VjIjW4GlUZAMYd2vXMi3b
```

Download a playlist in parallel (8 songs at once):
```bash
./spt.sh --threads 8 https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M
```

For the fastest download without a Deezer login, keep YouTube's native M4A audio and skip transcoding:
```bash
./spt.sh --format m4a --bitrate auto https://open.spotify.com/track/...
```

Download a complete album:
```bash
./spt.sh https://open.spotify.com/album/4m2880jivSbbyEGAKfITCa
```

### Interactive Mode

Simply run without arguments:
```bash
./spt.sh
```
SPT will display a banner and prompt you:
```
Paste Spotify link (or 'q' to quit):
```
You can download multiple tracks or playlists in the same session without restarting the app.

---

## ⚙️ CLI Options & Flags

| Flag | Description | Default |
|---|---|---|
| `[link]` | Spotify URL or URI (optional; prompts interactively if omitted) | `None` |
| `-o, --output` | Destination folder | `~/Downloads/SPT downloader` |
| `-f, --format` | Output audio format (`mp3`, `m4a`, `flac`, `opus`, `ogg`, `wav`) | `mp3` |
| `-b, --bitrate` | Bitrate quality (`320k`, `256k`, `192k`, `128k`, `auto`) | `320k` |
| `--engine` | Download backend: `auto`, `spotdl`, or `deezer` | `auto` |
| `--arl` | Deezer ARL token for ultra-fast direct CDN downloads | `None` |
| `--set-arl` | Save Deezer ARL token permanently into `~/.config/spt/config.json` | `None` |
| `--threads` | Parallel download threads for playlists & albums | `8` |
| `--no-fast` | Disable speed optimizations (enables all lyrics scraping queries) | `False` |
| `--flat` | Save all tracks directly without creating album/playlist subfolders | `False` |
| `--open` | Automatically open the download folder in Finder upon completion | `False` |
| `--cookie-file` | Path to a `cookies.txt` file (auto-detected if in project directory) | `None` |
| `--cookies-from-browser` | Load cookies directly from browser (e.g. `chrome`, `safari`, `firefox`) | `None` |
| `-v, --version` | Display version and exit | |
| `-h, --help` | Display help manual and examples | |

---

## 🧪 Running Tests

Run the unit test suite:

```bash
.venv/bin/python -m unittest discover -s tests
```

---

## 📁 Project Structure

```
spt/
├── .venv/                 # Python virtual environment
├── cookies.txt            # Optional local YouTube cookies (gitignored)
├── requirements.txt       # spotdl, rich, deemix, deezer-py
├── setup.sh               # One-step environment setup
├── spt.sh                 # Convenient CLI launcher executable
├── README.md              # Documentation
├── spt/
│   ├── __init__.py        # Package metadata & version
│   ├── __main__.py        # python -m spt entrypoint
│   ├── cli.py             # CLI parser, rich UI, interactive session
│   ├── config.py          # Persistent configuration & ARL management
│   ├── deezer_engine.py   # Deezer CDN download engine via Deemix
│   ├── downloader.py      # Download pipeline, multi-engine routing
│   └── validator.py       # Spotify link validation and ID extraction
└── tests/
    ├── test_cli.py        # CLI argument parser tests
    ├── test_config.py     # Config and ARL tests
    ├── test_downloader.py # Path & template logic tests
    └── test_validator.py  # Link validation unit tests
```
