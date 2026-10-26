"""Unit tests for downloader path and template logic."""

import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from spt.deezer_engine import is_deezer_available
from spt.downloader import build_output_template, download_spotify, get_default_output_dir
from spt.validator import SpotifyLinkInfo


class TestDownloaderLogic(unittest.TestCase):
    def test_default_output_dir(self):
        default_dir = get_default_output_dir()
        self.assertTrue(default_dir.endswith(os.path.join("Downloads", "SPT downloader")))

    def test_build_output_template_track(self):
        info = SpotifyLinkInfo(is_valid=True, link_type="track")
        tmpl = build_output_template("/tmp/spt", info)
        self.assertEqual(tmpl, "/tmp/spt/{artist} - {title}.{output-ext}")

    def test_build_output_template_album(self):
        info = SpotifyLinkInfo(is_valid=True, link_type="album")
        tmpl = build_output_template("/tmp/spt", info)
        self.assertEqual(tmpl, "/tmp/spt/{album}/{track-number} - {title}.{output-ext}")

    def test_build_output_template_playlist(self):
        info = SpotifyLinkInfo(is_valid=True, link_type="playlist")
        tmpl = build_output_template("/tmp/spt", info)
        self.assertEqual(tmpl, "/tmp/spt/{playlist}/{artist} - {title}.{output-ext}")

    def test_build_output_template_flat(self):
        info = SpotifyLinkInfo(is_valid=True, link_type="playlist")
        tmpl = build_output_template("/tmp/spt", info, flat=True)
        self.assertEqual(tmpl, "/tmp/spt/{artist} - {title}.{output-ext}")

    def test_deezer_dependencies_are_detected(self):
        self.assertTrue(is_deezer_available())

    @patch("spt.downloader.subprocess.Popen")
    @patch("spt.downloader.find_node_binary", return_value=None)
    @patch("spt.downloader.find_ffmpeg_binary", return_value=None)
    @patch("spt.downloader.find_cookie_file", return_value=None)
    @patch("spt.downloader.find_spotdl_binary", return_value="/usr/local/bin/spotdl")
    @patch("spt.downloader.get_deezer_arl", return_value=None)
    def test_fast_mode_skips_lyrics_and_uses_metadata_cache(
        self,
        _get_arl,
        _find_spotdl,
        _find_cookie,
        _find_ffmpeg,
        _find_node,
        popen,
    ):
        process = MagicMock()
        process.stdout = []
        process.returncode = 0
        popen.return_value = process
        info = SpotifyLinkInfo(
            is_valid=True,
            link_type="track",
            clean_url="https://open.spotify.com/track/test",
        )

        with tempfile.TemporaryDirectory() as output_dir:
            result = download_spotify(
                info,
                output_dir=output_dir,
                audio_format="m4a",
                bitrate="auto",
                engine="spotdl",
            )

        self.assertEqual(result, 0)
        command = popen.call_args.args[0]
        self.assertEqual(command[command.index("--bitrate") + 1], "auto")
        self.assertEqual(command[-2:], ["--use-cache-file", "--lyrics"])

    def test_deezer_rejects_unsupported_collection_links(self):
        info = SpotifyLinkInfo(
            is_valid=True,
            link_type="playlist",
            clean_url="https://open.spotify.com/playlist/test",
        )

        with tempfile.TemporaryDirectory() as output_dir:
            with self.assertRaisesRegex(ValueError, "track links only"):
                download_spotify(
                    info,
                    output_dir=output_dir,
                    engine="deezer",
                    arl="test-token",
                )


if __name__ == "__main__":
    unittest.main()
