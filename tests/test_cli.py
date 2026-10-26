"""Unit tests for SPT CLI argument parsing and flags."""

import unittest
from spt.cli import build_parser
from spt.downloader import get_default_output_dir


class TestCLIParser(unittest.TestCase):
    def setUp(self):
        self.parser = build_parser()

    def test_default_values(self):
        args = self.parser.parse_args([])
        self.assertIsNone(args.link)
        self.assertEqual(args.output, get_default_output_dir())
        self.assertEqual(args.format, "mp3")
        self.assertEqual(args.bitrate, "320k")
        self.assertFalse(args.flat)
        self.assertFalse(args.open)
        self.assertIsNone(args.cookie_file)
        self.assertIsNone(args.cookies_from_browser)
        self.assertEqual(args.engine, "auto")
        self.assertEqual(args.threads, 8)
        self.assertFalse(args.no_fast)
        self.assertIsNone(args.arl)
        self.assertIsNone(args.set_arl)

    def test_link_argument(self):
        test_url = "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT"
        args = self.parser.parse_args([test_url])
        self.assertEqual(args.link, test_url)

    def test_custom_output_and_format(self):
        args = self.parser.parse_args([
            "https://open.spotify.com/album/4m2880jivSbbyEGAKfITCa",
            "-o", "/custom/path",
            "-f", "flac",
            "-b", "256k",
            "--flat",
            "--open",
            "--cookie-file", "/path/to/cookies.txt",
            "--cookies-from-browser", "chrome",
            "--engine", "deezer",
            "--arl", "test_arl_token_12345",
            "--threads", "8",
            "--no-fast",
        ])
        self.assertEqual(args.output, "/custom/path")
        self.assertEqual(args.format, "flac")
        self.assertEqual(args.bitrate, "256k")
        self.assertTrue(args.flat)
        self.assertTrue(args.open)
        self.assertEqual(args.cookie_file, "/path/to/cookies.txt")
        self.assertEqual(args.cookies_from_browser, "chrome")
        self.assertEqual(args.engine, "deezer")
        self.assertEqual(args.arl, "test_arl_token_12345")
        self.assertEqual(args.threads, 8)
        self.assertTrue(args.no_fast)


if __name__ == "__main__":
    unittest.main()
