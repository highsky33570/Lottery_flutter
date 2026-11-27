"""Resource / data paths — works for source runs and PyInstaller frozen builds."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def bundle_dir() -> Path:
    """Read-only assets shipped inside the build (templates, static, fixtures)."""
    if is_frozen():
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def install_dir() -> Path:
    """Writable install root next to the binary (or backend/ in dev)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def templates_dir() -> Path:
    return bundle_dir() / "templates"


def static_dir() -> Path:
    return bundle_dir() / "static"


def bundled_fixtures_dir() -> Path:
    return bundle_dir() / "fixtures"
