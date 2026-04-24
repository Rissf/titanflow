"""Singleton in-memory application state shared across all API requests."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure src/ is on the path when running directly
_SRC = Path(__file__).resolve().parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import threading
from typing import Any

from conveyor_graph import ConveyorLayout
from dash_app.data_loader import load_layout_from_csv
from dash_app.state import layout_to_dict, dict_to_layout, compute_stats


class AppState:
    """Thread-safe singleton holding the current ConveyorLayout."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._layout: ConveyorLayout = load_layout_from_csv()

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def get_dict(self) -> dict[str, Any]:
        with self._lock:
            return layout_to_dict(self._layout)

    def get_stats(self) -> dict[str, Any]:
        with self._lock:
            return compute_stats(layout_to_dict(self._layout))

    def get_profile(self) -> list[list[float]]:
        """Return the unwrapped XZ profile as a list of [s, z] pairs."""
        with self._lock:
            profile = self._layout.unwrapped_xz_profile()
            return profile.tolist()

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def set_from_dict(self, data: dict[str, Any]) -> None:
        with self._lock:
            self._layout = dict_to_layout(data)

    def set_from_layout(self, layout: ConveyorLayout) -> None:
        with self._lock:
            self._layout = layout


# Module-level singleton
state = AppState()
