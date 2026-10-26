"""Core download engine for SPT using spotDL and Deezer (Deemix)."""

import os
import shutil
import subprocess
import sys
from typing import Callable, Optional

from spt.config import get_deezer_arl
from spt.deezer_engine import download_with_deezer, is_deezer_available
from spt.validator import SpotifyLinkInfo, validate_spotify_url

DEFAULT_DOWNLOAD_DIR = os.path.expanduser("~/Downloads/SPT downloader")


def get_default_output_dir() -> str:
    """Return the resolved default download directory path."""
    return os.path.abspath(DEFAULT_DOWNLOAD_DIR)


def find_spotdl_binary() -> str | None:
    """Locate the spotdl executable in venv or system PATH."""
    venv_spotdl = os.path.join(sys.prefix, "bin", "spotdl")
    if os.path.isfile(venv_spotdl) and os.access(venv_spotdl, os.X_OK):
        return venv_spotdl

    script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    local_venv_spotdl = os.path.join(script_dir, ".venv", "bin", "spotdl")
    if os.path.isfile(local_venv_spotdl) and os.access(local_venv_spotdl, os.X_OK):
        return local_venv_spotdl

    return shutil.which("spotdl")


def find_ffmpeg_binary() -> str | None:
    """Locate the ffmpeg executable."""
    common_paths = [
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
        "/usr/bin/ffmpeg",
    ]
    for path in common_paths:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return shutil.which("ffmpeg")


def find_node_binary() -> str | None:
    """Locate the Node.js executable."""
    common_paths = [
        "/opt/homebrew/bin/node",
        "/usr/local/bin/node",
        "/usr/bin/node",
    ]
    for path in common_paths:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return shutil.which("node")


def find_cookie_file(custom_path: Optional[str] = None) -> str | None:
    """Find a valid cookies.txt file from custom path, env var, or known locations."""
    candidates = []
    if custom_path:
        candidates.append(custom_path)

    env_cookie = os.getenv("COOKIES_FILE") or os.getenv("SPOTDL_COOKIE_FILE")
    if env_cookie:
        candidates.append(env_cookie)

    proj_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.append(os.path.join(proj_dir, "cookies.txt"))
    candidates.append(os.path.join(os.path.dirname(proj_dir), "yt-downloader", "cookies.txt"))
    candidates.append(os.path.expanduser("~/.spotdl/cookies.txt"))

    for p in candidates:
        if p and os.path.isfile(p) and os.path.getsize(p) > 0:
            return os.path.abspath(p)

    return None


def build_output_template(
    output_dir: str,
    link_info: SpotifyLinkInfo,
    flat: bool = False,
) -> str:
    """
    Construct the spotdl output path template.

    Templates:
    - flat: {output_dir}/{artist} - {title}.{output-ext}
    - playlist: {output_dir}/{playlist}/{artist} - {title}.{output-ext}
    - album: {output_dir}/{album}/{track-number} - {title}.{output-ext}
    - artist: {output_dir}/{artist}/{album}/{track-number} - {title}.{output-ext}
    - track: {output_dir}/{artist} - {title}.{output-ext}
    """
    if flat or not link_info.link_type:
        return os.path.join(output_dir, "{artist} - {title}.{output-ext}")

    if link_info.link_type == "playlist":
        return os.path.join(output_dir, "{playlist}", "{artist} - {title}.{output-ext}")
    elif link_info.link_type == "album":
        return os.path.join(output_dir, "{album}", "{track-number} - {title}.{output-ext}")
    elif link_info.link_type == "artist":
        return os.path.join(
            output_dir, "{artist}", "{album}", "{track-number} - {title}.{output-ext}"
        )
    else:
        return os.path.join(output_dir, "{artist} - {title}.{output-ext}")


def download_spotify(
    url_or_info: str | SpotifyLinkInfo,
    output_dir: Optional[str] = None,
    audio_format: str = "mp3",
    bitrate: str = "320k",
    flat: bool = False,
    cookie_file: Optional[str] = None,
    cookies_from_browser: Optional[str] = None,
    engine: str = "auto",
    arl: Optional[str] = None,
    threads: int = 8,
    fast: bool = True,
    extra_args: Optional[list[str]] = None,
    on_output_line: Optional[Callable[[str], None]] = None,
) -> int:
    """
    Download Spotify media to the target directory.

    Args:
        url_or_info: Spotify URL string or SpotifyLinkInfo object.
        output_dir: Target base folder. Defaults to ~/Downloads/SPT downloader.
        audio_format: Output format (mp3, m4a, flac, opus, ogg, wav).
        bitrate: Audio bitrate (e.g., 320k, 256k, 128k, disable).
        flat: Whether to skip organizing albums/playlists into subfolders.
        cookie_file: Path to cookies.txt file.
        cookies_from_browser: Browser name to extract cookies from (e.g., chrome).
        engine: Backend engine ('auto', 'spotdl', 'deezer').
        arl: Deezer ARL token (for Deezer engine).
        threads: Concurrency for multi-song downloads (default: 8).
        fast: Enable metadata caching and skip lyrics network requests.
        extra_args: Additional command line flags to forward to spotdl.
        on_output_line: Optional callback function invoked for each stdout/stderr line.

    Returns:
        Process exit code (0 for success).
    """
    if isinstance(url_or_info, str):
        link_info = validate_spotify_url(url_or_info)
    else:
        link_info = url_or_info

    if not link_info.is_valid:
        raise ValueError(link_info.error_message or "Invalid Spotify link")

    resolved_dir = os.path.abspath(output_dir or get_default_output_dir())
    os.makedirs(resolved_dir, exist_ok=True)

    # 1. Check if Deezer engine is requested or available
    resolved_arl = get_deezer_arl(arl)
    deezer_supported_link = link_info.link_type == "track"
    deezer_supported_format = audio_format in {"mp3", "flac"}
    if engine == "deezer" and not deezer_supported_link:
        raise ValueError(
            "The Deezer engine currently supports Spotify track links only. "
            "Use --engine spotdl for albums, playlists, and artists."
        )
    if engine == "deezer" and not deezer_supported_format:
        raise ValueError(
            "The Deezer engine supports direct MP3 and FLAC output only. "
            "Use --engine spotdl for other formats."
        )
    if engine == "deezer" and not resolved_arl:
        raise ValueError("The Deezer engine requires an ARL token.")

    use_deezer = deezer_supported_link and deezer_supported_format and (
        engine == "deezer"
        or (engine == "auto" and resolved_arl and is_deezer_available())
    )

    if use_deezer:
        if not is_deezer_available():
            if engine == "deezer":
                raise RuntimeError("Deezer engine requires deemix package: pip install deemix")
        elif resolved_arl:
            try:
                if on_output_line:
                    on_output_line("Using ultra-fast Deezer CDN engine...")
                return download_with_deezer(
                    spotify_url_or_info=link_info,
                    arl=resolved_arl,
                    output_dir=resolved_dir,
                    audio_format=audio_format,
                    bitrate=bitrate,
                    threads=threads,
                    on_output_line=on_output_line,
                )
            except Exception as exc:
                if engine == "deezer":
                    raise exc
                if on_output_line:
                    on_output_line(f"Deezer engine warning ({exc}), falling back to spotDL...")

    # 2. SpotDL Engine (Optimized)
    spotdl_path = find_spotdl_binary()
    if not spotdl_path:
        raise RuntimeError(
            "spotdl executable not found. Please install dependencies with:\n"
            "  pip install -r requirements.txt\n"
            "or run ./setup.sh"
        )

    output_template = build_output_template(resolved_dir, link_info, flat=flat)

    cmd = [
        spotdl_path,
        "download",
        link_info.clean_url,
        "--output",
        output_template,
        "--format",
        audio_format,
        "--threads",
        str(threads),
    ]

    if bitrate:
        cmd.extend(["--bitrate", bitrate])

    ffmpeg_path = find_ffmpeg_binary()
    if ffmpeg_path:
        cmd.extend(["--ffmpeg", ffmpeg_path])

    # Auto-resolve cookies if available
    cookies_path = find_cookie_file(cookie_file)
    if cookies_path:
        cmd.extend(["--cookie-file", cookies_path])

    # Configure JS runtime for yt-dlp to solve signature challenges
    yt_dlp_args = []
    node_path = find_node_binary()
    if node_path:
        yt_dlp_args.append(f"--js-runtimes node:{node_path}")

    if cookies_from_browser and not cookies_path:
        yt_dlp_args.append(f"--cookies-from-browser {cookies_from_browser}")

    if yt_dlp_args:
        cmd.extend(["--yt-dlp-args", " ".join(yt_dlp_args)])

    if extra_args:
        cmd.extend(extra_args)

    if fast:
        # Persist Spotify metadata and skip all lyrics network requests.
        cmd.extend(["--use-cache-file", "--lyrics"])

    # Ensure system PATH includes deno, node, ffmpeg, and local bin
    env = os.environ.copy()
    existing_path = env.get("PATH", "")
    add_paths = [
        os.path.expanduser("~/.spotdl/deno"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
    ]
    new_paths = [p for p in add_paths if p not in existing_path and os.path.exists(p)]
    if new_paths:
        env["PATH"] = ":".join(new_paths) + ":" + existing_path

    # Run the spotdl process and stream output
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        env=env,
    )

    if proc.stdout:
        for line in proc.stdout:
            clean_line = line.rstrip()
            if on_output_line:
                on_output_line(clean_line)
            else:
                print(clean_line)

    proc.wait()
    return proc.returncode
