"""Layout-level routes: get, upload CSV, replace entire layout."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from typing import Any

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from api.app_state import state
from dash_app.data_loader import parse_csv_bytes

router = APIRouter(prefix="/api/layout", tags=["layout"])


class NodeLinkPayload(BaseModel):
    """Full node-link graph replacement payload."""
    nodes: list[dict[str, Any]]
    links: list[dict[str, Any]]


@router.get("")
def get_layout() -> dict[str, Any]:
    """Return the current layout as node-link JSON."""
    data = state.get_dict()
    profile = state.get_profile()
    data["unwrapped_profile"] = profile
    return data


@router.get("/stats")
def get_stats() -> dict[str, Any]:
    """Return human-readable stats (node counts, belt length, elevation)."""
    return state.get_stats()


@router.post("/upload")
async def upload_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    """Accept a CSV upload, parse it, replace the current layout."""
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")
    raw = await file.read()
    try:
        layout = parse_csv_bytes(raw)
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    state.set_from_layout(layout)
    data = state.get_dict()
    data["unwrapped_profile"] = state.get_profile()
    return data


@router.put("")
def replace_layout(payload: NodeLinkPayload) -> dict[str, Any]:
    """Replace the entire layout from a node-link JSON payload."""
    try:
        state.set_from_dict({"nodes": payload.nodes, "links": payload.links})
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    data = state.get_dict()
    data["unwrapped_profile"] = state.get_profile()
    return data
