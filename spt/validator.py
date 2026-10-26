"""Spotify URL and URI validation utilities."""

from dataclasses import dataclass
import re
from urllib.parse import urlparse, parse_qs


@dataclass
class SpotifyLinkInfo:
    """Represents parsed information about a Spotify link."""
    is_valid: bool
    link_type: str | None = None
    item_id: str | None = None
    clean_url: str = ""
    original_input: str = ""
    error_message: str | None = None


# Supported media types on Spotify
SUPPORTED_TYPES = {"track", "album", "playlist", "artist", "episode", "show"}

# Regex for open.spotify.com URLs
# Example: https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT?si=abc
SPOTIFY_URL_PATTERN = re.compile(
    r"^https?://open\.spotify\.com/(?:intl-[a-z]{2}/)?(track|album|playlist|artist|episode|show)/([a-zA-Z0-9]+)",
    re.IGNORECASE,
)

# Regex for spotify:type:id URIs
# Example: spotify:track:4cOdK2wGLETKBW3PvgPWqT
SPOTIFY_URI_PATTERN = re.compile(
    r"^spotify:(track|album|playlist|artist|episode|show):([a-zA-Z0-9]+)",
    re.IGNORECASE,
)

# Regex for spotify short links (spotify.link / link.tospotify.com)
SPOTIFY_SHORT_LINK_PATTERN = re.compile(
    r"^https?://(spotify\.link|spotify\.app\.link)/[a-zA-Z0-9]+",
    re.IGNORECASE,
)


def validate_spotify_url(input_str: str) -> SpotifyLinkInfo:
    """
    Validate and extract information from a Spotify link or URI.

    Args:
        input_str: The URL or URI string provided by the user.

    Returns:
        SpotifyLinkInfo with details on validity, media type, and clean link.
    """
    cleaned = input_str.strip().strip("'\"")

    if not cleaned:
        return SpotifyLinkInfo(
            is_valid=False,
            original_input=input_str,
            error_message="Input is empty. Please provide a Spotify link.",
        )

    # 1. Check open.spotify.com URL
    url_match = SPOTIFY_URL_PATTERN.search(cleaned)
    if url_match:
        link_type = url_match.group(1).lower()
        item_id = url_match.group(2)
        clean_url = f"https://open.spotify.com/{link_type}/{item_id}"
        return SpotifyLinkInfo(
            is_valid=True,
            link_type=link_type,
            item_id=item_id,
            clean_url=clean_url,
            original_input=cleaned,
        )

    # 2. Check Spotify URI (spotify:track:...)
    uri_match = SPOTIFY_URI_PATTERN.search(cleaned)
    if uri_match:
        link_type = uri_match.group(1).lower()
        item_id = uri_match.group(2)
        clean_url = f"https://open.spotify.com/{link_type}/{item_id}"
        return SpotifyLinkInfo(
            is_valid=True,
            link_type=link_type,
            item_id=item_id,
            clean_url=clean_url,
            original_input=cleaned,
        )

    # 3. Check Spotify short link (spotify.link)
    if SPOTIFY_SHORT_LINK_PATTERN.search(cleaned):
        return SpotifyLinkInfo(
            is_valid=True,
            link_type="shortlink",
            clean_url=cleaned,
            original_input=cleaned,
        )

    # 4. Check if it's a generic Spotify URL without recognized type
    if "spotify.com" in cleaned.lower():
        return SpotifyLinkInfo(
            is_valid=False,
            original_input=cleaned,
            error_message=(
                "The link is a Spotify URL, but doesn't seem to point to a track, "
                "album, playlist, or artist. Supported paths include /track/, /album/, "
                "/playlist/, /artist/."
            ),
        )

    return SpotifyLinkInfo(
        is_valid=False,
        original_input=cleaned,
        error_message=(
            "Invalid link. Expected a Spotify URL (e.g., https://open.spotify.com/track/...) "
            "or Spotify URI (e.g., spotify:track:...)."
        ),
    )
