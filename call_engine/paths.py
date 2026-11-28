"""Project paths for normal Python runs and frozen (.exe) builds."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def project_root() -> Path:
    """Writable root: folder with SinTam.exe / .env (or the repo root)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def bundle_root() -> Path:
    """Read-only bundle: PyInstaller extract dir, or repo root when not frozen."""
    if is_frozen():
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parents[1]


def env_file() -> Path:
    return project_root() / ".env"


def static_dir() -> Path:
    if is_frozen():
        return bundle_root() / "call_engine" / "static"
    return Path(__file__).resolve().parent / "static"


def recordings_dir() -> Path:
    return project_root() / "recordings"
