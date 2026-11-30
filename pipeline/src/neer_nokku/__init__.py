"""Neer Nokku geospatial pipeline: terrain, drainage, land cover, rainfall,
flood evidence, citizen reports -> cell-level susceptibility -> ward/zone rollup.

Every public function in this package documents its source data, licence,
and known limitations in its docstring so the processing log in the exported
metadata stays honest and reproducible.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = REPO_ROOT / "config" / "app.config.json"


def load_app_config() -> dict:
    """Single source of truth for the app name and shared constants.

    Both the Python pipeline and the Next.js app read this same file so the
    product can be renamed by editing one JSON file.
    """
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
