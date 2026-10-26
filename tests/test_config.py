"""Unit tests for config module."""

import os
import tempfile
import unittest
from spt.config import get_deezer_arl, load_config, save_config


class TestConfig(unittest.TestCase):
    def test_get_deezer_arl_cli_priority(self):
        arl = get_deezer_arl(cli_arl="cli_token_abc")
        self.assertEqual(arl, "cli_token_abc")

    def test_get_deezer_arl_env_var(self):
        os.environ["DEEZER_ARL"] = "env_token_xyz"
        try:
            arl = get_deezer_arl(cli_arl=None)
            self.assertEqual(arl, "env_token_xyz")
        finally:
            del os.environ["DEEZER_ARL"]


if __name__ == "__main__":
    unittest.main()
