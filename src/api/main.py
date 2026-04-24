"""FastAPI application entry point.

Run with:
    cd <project-root>
    uv run src/api/main.py

Or:
    uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.routes import layout, node, export

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Conveyor Layout API",
    description="REST backend for the belt conveyor 2D/3D layout editor.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# CORS — allow the Vite dev server (port 5173) during development
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(layout.router)
app.include_router(node.router)
app.include_router(export.router)

# ---------------------------------------------------------------------------
# Serve built frontend (production)
# If frontend/dist/ exists, serve it at /; otherwise API-only mode.
# ---------------------------------------------------------------------------

_FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"

if _FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="static")


# ---------------------------------------------------------------------------
# Dev entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    import tomllib

    _config_path = Path(__file__).resolve().parent.parent.parent / "config.toml"
    with open(_config_path, "rb") as _f:
        _cfg = tomllib.load(_f)

    uvicorn.run(
        "api.main:app",
        host=_cfg["app"].get("host", "127.0.0.1"),
        port=8000,
        reload=True,
        reload_dirs=[str(_SRC)],
    )
