"""Node-level CRUD routes."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.app_state import state
from dash_app.snapping import closest_edge_to_point
from dash_app.state import insert_node_on_edge, delete_node, update_node, dict_to_layout

router = APIRouter(prefix="/api/node", tags=["node"])


class AddNodeRequest(BaseModel):
    x: float
    y: float
    z: float | None = None  # if None, interpolated from nearest edge
    strand: int | None = None  # if set, insert on the nearest edge of this strand
    tags: list[str] | None = None  # optional tags for the new node


class PatchNodeRequest(BaseModel):
    x: float | None = None
    y: float | None = None
    z: float | None = None
    tags: list[str] | None = None


def _enriched(data: dict[str, Any]) -> dict[str, Any]:
    """Attach unwrapped profile to the dict before returning."""
    data["unwrapped_profile"] = state.get_profile()
    return data


@router.post("")
def add_node(req: AddNodeRequest) -> dict[str, Any]:
    """Insert a new node at (x, y) on the nearest edge. Z is interpolated if not provided."""
    data = state.get_dict()

    # Find closest edge — function expects a ConveyorLayout object
    layout = dict_to_layout(data)
    edge_idx = closest_edge_to_point(req.x, req.y, layout, strand=req.strand)
    if edge_idx is None:
        raise HTTPException(status_code=422, detail="Could not determine insertion edge.")

    # Interpolate Z from edge endpoints if not supplied
    if req.z is None:
        nodes = data["nodes"]
        n = len(nodes)
        src = nodes[edge_idx]
        tgt = nodes[(edge_idx + 1) % n]
        z = (src["z"] + tgt["z"]) / 2.0
    else:
        z = req.z

    new_data = insert_node_on_edge(data, req.x, req.y, z, edge_idx, tags=req.tags)
    state.set_from_dict(new_data)
    return _enriched(state.get_dict())


@router.delete("/{node_id}")
def remove_node(node_id: int) -> dict[str, Any]:
    """Delete the node at the given index."""
    data = state.get_dict()
    try:
        new_data = delete_node(data, node_id)
    except (ValueError, IndexError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    state.set_from_dict(new_data)
    return _enriched(state.get_dict())


@router.patch("/{node_id}")
def patch_node(node_id: int, req: PatchNodeRequest) -> dict[str, Any]:
    """Update x, y, z, and/or tags of a single node."""
    data = state.get_dict()
    if node_id < 0 or node_id >= len(data["nodes"]):
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found.")
    new_data = update_node(
        data, node_id,
        x=req.x, y=req.y, z=req.z, tags=req.tags,
    )
    state.set_from_dict(new_data)
    return _enriched(state.get_dict())
