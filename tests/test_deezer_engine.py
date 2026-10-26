"""Unit tests for fast Spotify-to-Deezer metadata matching."""

import json
import unittest
from unittest.mock import MagicMock, patch

from spt.deezer_engine import fetch_spotify_track_metadata, search_deezer_track


class TestDeezerEngine(unittest.TestCase):
    @patch("spt.deezer_engine.urllib.request.urlopen")
    def test_fetches_track_metadata_from_spotify_embed(self, urlopen):
        payload = {
            "props": {
                "pageProps": {
                    "state": {
                        "data": {
                            "entity": {
                                "title": "Blinding Lights",
                                "artists": [{"name": "The Weeknd"}],
                                "duration": 200040,
                            }
                        }
                    }
                }
            }
        }
        response = MagicMock()
        response.read.return_value = (
            '<script id="__NEXT_DATA__" type="application/json">'
            + json.dumps(payload)
            + "</script>"
        ).encode()
        response.__enter__.return_value = response
        urlopen.return_value = response

        metadata = fetch_spotify_track_metadata(
            "https://open.spotify.com/track/0VjIjW4GlUZAMYd2vXMi3b"
        )

        self.assertEqual(metadata["title"], "Blinding Lights")
        self.assertEqual(metadata["artist"], "The Weeknd")
        self.assertEqual(metadata["duration"], 200)

    @patch("spt.deezer_engine.urllib.request.urlopen")
    def test_deezer_match_uses_artist_and_duration(self, urlopen):
        response = MagicMock()
        response.read.return_value = json.dumps(
            {
                "data": [
                    {
                        "id": 1,
                        "title": "Stay",
                        "artist": {"name": "A Cover Artist"},
                        "duration": 240,
                        "rank": 900000,
                    },
                    {
                        "id": 2,
                        "title": "Stay",
                        "artist": {"name": "Rihanna"},
                        "duration": 242,
                        "rank": 800000,
                    },
                ]
            }
        ).encode()
        response.__enter__.return_value = response
        urlopen.return_value = response

        match = search_deezer_track("Stay", artist="Rihanna", duration=242)

        self.assertIsNotNone(match)
        self.assertEqual(match["id"], 2)


if __name__ == "__main__":
    unittest.main()
