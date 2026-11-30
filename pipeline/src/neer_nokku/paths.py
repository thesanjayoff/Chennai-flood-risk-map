from __future__ import annotations

from pathlib import Path

from neer_nokku import REPO_ROOT

DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
WORK_DIR = DATA_DIR / "work"
SEED_DIR = DATA_DIR / "seed"
PROCESSED_DIR = DATA_DIR / "processed"
APP_PUBLIC_DATA_DIR = REPO_ROOT / "app" / "public" / "data"
SOURCES_PATH = REPO_ROOT / "data" / "sources.json"


def ensure_dirs(*dirs: Path) -> None:
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
