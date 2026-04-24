"""Export routes: CSV and JSON download."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import json

from fastapi import APIRouter
from fastapi.responses import Response

from api.app_state import state
from dash_app.data_loader import nodes_to_csv_string
from dash_app.state import dict_to_layout

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/csv")
def export_csv() -> Response:
    """Download the current layout as a CSV file."""
    data = state.get_dict()
    layout = dict_to_layout(data)
    csv_str = nodes_to_csv_string(layout)
    return Response(
        content=csv_str.encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=conveyor_layout.csv"},
    )


@router.get("/json")
def export_json() -> Response:
    """Download the current layout as a node-link JSON file."""
    data = state.get_dict()
    return Response(
        content=json.dumps(data, indent=2).encode("utf-8"),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=conveyor_layout.json"},
    )
