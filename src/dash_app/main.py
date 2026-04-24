"""Entry point for uv run.

Usage (from project root):
    uv run src/dash_app/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure src/ is on the path so both conveyor_graph and dash_app are importable
_src = Path(__file__).resolve().parent.parent
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from dash_app.config import CFG  # noqa: E402 — path must be set first
from dash_app.app import app      # noqa: E402 — registers all callbacks via imports

if __name__ == "__main__":
    app.run(
        host=CFG.app.host,
        port=CFG.app.port,
        debug=CFG.app.debug,
    )
