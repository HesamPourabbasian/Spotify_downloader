"""Unit tests for Spotify link validation and parsing."""

import unittest
from spt.validator import validate_spotify_url


class TestSpotifyValidator(unittest.TestCase):
    def test_valid_track_url(self):
        url = "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT"
        info = validate_spotify_url(url)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "track")
        self.assertEqual(info.item_id, "4cOdK2wGLETKBW3PvgPWqT")
        self.assertEqual(info.clean_url, "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")

    def test_valid_track_url_with_query_params(self):
        url = "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT?si=abc123def456"
        info = validate_spotify_url(url)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "track")
        self.assertEqual(info.item_id, "4cOdK2wGLETKBW3PvgPWqT")
        self.assertEqual(info.clean_url, "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")

    def test_valid_album_url(self):
        url = "https://open.spotify.com/album/4m2880jivSbbyEGAKfITCa"
        info = validate_spotify_url(url)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "album")
        self.assertEqual(info.item_id, "4m2880jivSbbyEGAKfITCa")

    def test_valid_playlist_url(self):
        url = "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M"
        info = validate_spotify_url(url)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "playlist")
        self.assertEqual(info.item_id, "37i9dQZF1DXcBWIGoYBM5M")

    def test_valid_artist_url(self):
        url = "https://open.spotify.com/artist/06HL4z0CvFAxyc27GXpf02"
        info = validate_spotify_url(url)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "artist")
        self.assertEqual(info.item_id, "06HL4z0CvFAxyc27GXpf02")

    def test_valid_international_url(self):
        url = "https://open.spotify.com/intl-de/track/4cOdK2wGLETKBW3PvgPWqT"
        info = validate_spotify_url(url)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "track")
        self.assertEqual(info.item_id, "4cOdK2wGLETKBW3PvgPWqT")
        self.assertEqual(info.clean_url, "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")

    def test_valid_spotify_uri(self):
        uri = "spotify:track:4cOdK2wGLETKBW3PvgPWqT"
        info = validate_spotify_url(uri)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "track")
        self.assertEqual(info.item_id, "4cOdK2wGLETKBW3PvgPWqT")
        self.assertEqual(info.clean_url, "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")

    def test_valid_short_link(self):
        url = "https://spotify.link/x89s7da"
        info = validate_spotify_url(url)
        self.assertTrue(info.is_valid)
        self.assertEqual(info.link_type, "shortlink")

    def test_invalid_url(self):
        url = "https://youtube.com/watch?v=12345"
        info = validate_spotify_url(url)
        self.assertFalse(info.is_valid)
        self.assertIn("Invalid link", info.error_message)

    def test_empty_string(self):
        info = validate_spotify_url("")
        self.assertFalse(info.is_valid)
        self.assertIn("empty", info.error_message)


if __name__ == "__main__":
    unittest.main()
