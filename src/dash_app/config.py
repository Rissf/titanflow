"""Read config.toml and expose typed configuration values.

Uses tomllib (stdlib since Python 3.11). The config file is located at
the project root (two levels up from this file: src/dash_app/config.py).
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_CONFIG_PATH = _PROJECT_ROOT / "config.toml"


@dataclass(frozen=True)
class AppConfig:
    default_dataset: Path
    host: str
    port: int
    debug: bool


@dataclass(frozen=True)
class SnappingConfig:
    snap_threshold_px: int
    snap_midpoints: bool


@dataclass(frozen=True)
class ViewsConfig:
    carry_colour: str
    return_colour: str
    selected_colour: str
    snap_colour: str
    marker_size: int


@dataclass(frozen=True)
class Config:
    app: AppConfig
    snapping: SnappingConfig
    views: ViewsConfig


def load_config(path: Path = _CONFIG_PATH) -> Config:
    """Load and parse config.toml, returning a typed Config object."""
    with open(path, "rb") as f:
        raw = tomllib.load(f)

    app_raw = raw["app"]
    snapping_raw = raw["snapping"]
    views_raw = raw["views"]

    return Config(
        app=AppConfig(
            default_dataset=_PROJECT_ROOT / app_raw["default_dataset"],
            host=app_raw["host"],
            port=int(app_raw["port"]),
            debug=bool(app_raw["debug"]),
        ),
        snapping=SnappingConfig(
            snap_threshold_px=int(snapping_raw["snap_threshold_px"]),
            snap_midpoints=bool(snapping_raw["snap_midpoints"]),
        ),
        views=ViewsConfig(
            carry_colour=views_raw["carry_colour"],
            return_colour=views_raw["return_colour"],
            selected_colour=views_raw["selected_colour"],
            snap_colour=views_raw["snap_colour"],
            marker_size=int(views_raw["marker_size"]),
        ),
    )


# Module-level singleton — import this everywhere instead of calling load_config()
CFG = load_config()
