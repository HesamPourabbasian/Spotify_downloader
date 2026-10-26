"""Configuration management for SPT."""

import json
import os
from typing import Any, Dict

CONFIG_DIR = os.path.expanduser("~/.config/spt")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
DEEMIX_CONFIG_FILE = os.path.expanduser("~/.config/deemix/config.json")


def load_config() -> Dict[str, Any]:
    """Load configuration from ~/.config/spt/config.json."""
    if os.path.isfile(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_config(updates: Dict[str, Any]) -> None:
    """Save or update configuration in ~/.config/spt/config.json."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    current = load_config()
    current.update(updates)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(current, f, indent=2)


def get_deezer_arl(cli_arl: str | None = None) -> str | None:
    """
    Get Deezer ARL from CLI arg, environment variable, SPT config, or Deemix config.
    """
    if cli_arl:
        return cli_arl.strip()

    env_arl = os.getenv("DEEZER_ARL") or os.getenv("ARL")
    if env_arl:
        return env_arl.strip()

    cfg = load_config()
    if cfg.get("deezer_arl"):
        return str(cfg["deezer_arl"]).strip()

    # Fallback to deemix's native config file
    if os.path.isfile(DEEMIX_CONFIG_FILE):
        try:
            with open(DEEMIX_CONFIG_FILE, "r", encoding="utf-8") as f:
                d_cfg = json.load(f)
                arl = d_cfg.get("arl") or d_cfg.get("login", {}).get("arl")
                if arl:
                    return str(arl).strip()
        except Exception:
            pass

    return None
