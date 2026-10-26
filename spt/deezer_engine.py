"""Deezer downloading engine using Deemix for ultra-fast CDN downloads."""

import json
import logging
import os
import re
from typing import Callable, Optional
import urllib.parse
import urllib.request

try:
    from deezer import Deezer
    import deemix
    from deemix.downloader import Downloader
    from deemix.settings import DEFAULTS as DEEMIX_DEFAULTS

    HAS_DEEMIX = True
except ImportError:
    HAS_DEEMIX = False

from spt.validator import SpotifyLinkInfo, validate_spotify_url

logger = logging.getLogger(__name__)


def is_deezer_available() -> bool:
    """Return True if deemix and deezer packages are installed."""
    return HAS_DEEMIX


def fetch_spotify_track_metadata(spotify_url: str) -> dict:
    """
    Fetch title, artist, and duration from Spotify's public embed page.
    """
    embed_url = spotify_url.replace("open.spotify.com/", "open.spotify.com/embed/", 1)
    req = urllib.request.Request(
        embed_url,
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        page = resp.read().decode("utf-8")

    match = re.search(
        r'<script[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>',
        page,
        re.DOTALL,
    )
    if not match:
        raise ValueError("Spotify embed metadata was not found.")

    data = json.loads(match.group(1))
    entity = data["props"]["pageProps"]["state"]["data"]["entity"]
    artists = [artist["name"] for artist in entity.get("artists", []) if artist.get("name")]

    return {
        "title": entity.get("title") or entity.get("name", ""),
        "artist": artists[0] if artists else "",
        "duration": round(entity.get("duration", 0) / 1000),
    }


def _normalize(value: str) -> str:
    """Normalize names for resilient catalog matching."""
    return "".join(character for character in value.casefold() if character.isalnum())


def search_deezer_track(
    title: str,
    artist: str = "",
    duration: int = 0,
) -> Optional[dict]:
    """
    Search Deezer and return the candidate closest to Spotify's metadata.
    """
    query = " ".join(part for part in (title, artist) if part)
    url = f"https://api.deezer.com/search?q={urllib.parse.quote(query)}&limit=5"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            items = data.get("data", [])
            if items:
                target_title = _normalize(title)
                target_artist = _normalize(artist)

                def score(item: dict) -> tuple[int, int]:
                    item_title = _normalize(item.get("title", ""))
                    item_artist = _normalize(item.get("artist", {}).get("name", ""))
                    match_score = 0
                    match_score += 4 if item_title == target_title else 0
                    match_score += 3 if target_artist and item_artist == target_artist else 0
                    match_score += 1 if target_title in item_title or item_title in target_title else 0
                    match_score += 1 if target_artist and (
                        target_artist in item_artist or item_artist in target_artist
                    ) else 0
                    match_score += 2 if duration and abs(item.get("duration", 0) - duration) <= 2 else 0
                    return match_score, item.get("rank", 0)

                return max(items, key=score)
    except Exception as exc:
        logger.warning(f"Deezer search error: {exc}")
    return None


def download_with_deezer(
    spotify_url_or_info: str | SpotifyLinkInfo,
    arl: str,
    output_dir: str,
    audio_format: str = "mp3",
    bitrate: str = "320k",
    threads: int = 8,
    on_output_line: Optional[Callable[[str], None]] = None,
) -> int:
    """
    Download a track via Deezer/Deemix using a Deezer ARL token.

    Args:
        spotify_url_or_info: Spotify URL or SpotifyLinkInfo.
        arl: Deezer user ARL token.
        output_dir: Output folder (e.g. ~/Downloads/SPT downloader).
        audio_format: Direct output format (mp3 or flac).
        bitrate: Preferred MP3 bitrate (320k or 128k).
        threads: Number of concurrent downloads for collections.
        on_output_line: Callback for progress output.

    Returns:
        0 on success, non-zero on failure.
    """
    if not HAS_DEEMIX:
        raise RuntimeError("deemix and deezer-py are required for the Deezer engine.")

    if not arl or not arl.strip():
        raise ValueError("Deezer engine requires a valid Deezer ARL token.")

    def log(msg: str) -> None:
        if on_output_line:
            on_output_line(msg)
        else:
            print(msg)

    # 1. Log in to Deezer
    dz = Deezer()
    logged_in = dz.login_via_arl(arl.strip())
    if not logged_in:
        raise ValueError(
            "Deezer login failed with the provided ARL.\n"
            "Please check that your ARL token is valid and not expired."
        )

    log(f"Logged into Deezer as: {dz.current_user.get('name', 'User')}")

    # 2. Extract Spotify metadata
    if isinstance(spotify_url_or_info, str):
        link_info = validate_spotify_url(spotify_url_or_info)
    else:
        link_info = spotify_url_or_info

    log(f"Resolving Spotify track on Deezer: {link_info.clean_url}")
    sp_meta = fetch_spotify_track_metadata(link_info.clean_url)
    track_title = sp_meta.get("title", "")
    track_artist = sp_meta.get("artist", "")
    if not track_title:
        raise ValueError("Could not extract track metadata from Spotify link.")

    search_label = f"{track_title} - {track_artist}" if track_artist else track_title
    log(f"Searching Deezer for: {search_label}")
    dz_track = search_deezer_track(
        track_title,
        artist=track_artist,
        duration=sp_meta.get("duration", 0),
    )
    if not dz_track:
        raise RuntimeError(f"Track '{track_title}' was not found in Deezer catalog.")

    deezer_url = dz_track.get("link") or f"https://www.deezer.com/track/{dz_track['id']}"
    log(f"Found on Deezer: {dz_track.get('title')} - {dz_track.get('artist', {}).get('name')}")
    log(f"Deezer URL: {deezer_url}")

    # 3. Configure Deemix settings
    settings = DEEMIX_DEFAULTS.copy()
    settings["downloadLocation"] = os.path.abspath(output_dir)
    settings["tracknameTemplate"] = "%artist% - %title%"
    settings["overwriteFile"] = "y"
    settings["queueConcurrency"] = max(1, threads)
    settings["embeddedArtworkSize"] = 640

    # Map bitrate
    # Deemix bitrates: 9 = FLAC, 3 = 320kbps, 1 = 128kbps
    if audio_format == "flac":
        target_bitrate = 9
    elif "128" in bitrate:
        target_bitrate = 1
    else:
        target_bitrate = 3

    # 4. Generate download object and start download
    download_obj = deemix.generateDownloadObject(dz, deezer_url, target_bitrate)
    downloader = Downloader(dz, download_obj, settings)

    log("Downloading directly from Deezer CDN...")
    downloader.start()

    log(f"Successfully downloaded to: {output_dir}")
    return 0
