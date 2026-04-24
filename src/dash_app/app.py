"""Conveyor Layout Editor — Dash application entry point.

Run with:
    cd <project-root>
    python -m dash_app.app

Or via the .venv:
    .venv\\Scripts\\python.exe -m dash_app.app
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure src/ is on the Python path when running directly
_SRC = Path(__file__).resolve().parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html

from dash_app.config import CFG
from dash_app.data_loader import load_layout_from_csv
from dash_app.state import layout_to_dict

# ---------------------------------------------------------------------------
# Initialise app
# ---------------------------------------------------------------------------

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    title="Conveyor Layout Editor",
    # Suppress errors for callbacks registered in other modules
    suppress_callback_exceptions=True,
)
server = app.server  # expose for production WSGI servers if needed

# Default initial state — loaded once at startup
_initial_layout = load_layout_from_csv()
_initial_state = layout_to_dict(_initial_layout)

# ---------------------------------------------------------------------------
# Reusable UI helpers
# ---------------------------------------------------------------------------

def _control_panel() -> dbc.Card:
    return dbc.Card(
        dbc.CardBody([
            dbc.Row([
                dbc.Col(
                    dcc.Upload(
                        id="upload-csv",
                        children=dbc.Button(
                            "Upload CSV",
                            id="btn-upload",
                            color="secondary",
                            size="sm",
                            className="w-100",
                        ),
                        accept=".csv",
                        multiple=False,
                    ),
                    width=4,
                ),
                dbc.Col(
                    dbc.Button(
                        "Add Node",
                        id="btn-add-node",
                        color="primary",
                        size="sm",
                        className="w-100",
                        n_clicks=0,
                    ),
                    width=4,
                ),
                dbc.Col(
                    dbc.Button(
                        "Delete Node",
                        id="btn-delete-node",
                        color="danger",
                        size="sm",
                        className="w-100",
                        disabled=True,
                        n_clicks=0,
                    ),
                    width=4,
                ),
            ], className="g-2"),
            dbc.Row(
                dbc.Col(
                    html.Small(
                        id="mode-indicator",
                        children="Mode: idle  |  Click a node to select it, then click empty space to move it",
                        className="text-muted",
                    ),
                    width=12,
                ),
                className="mt-2",
            ),
            dbc.Row(
                dbc.Col(
                    dbc.Alert(
                        id="error-alert",
                        is_open=False,
                        color="danger",
                        duration=4000,
                        className="mt-2 mb-0 py-2",
                    ),
                    width=12,
                ),
            ),
        ]),
        className="mb-2",
    )


def _stats_bar() -> html.Div:
    return html.Div(
        id="stats-bar",
        className="d-flex gap-4 text-muted small mb-2 px-1",
    )


def _side_view_card() -> dbc.Card:
    return dbc.Card([
        dbc.CardHeader("Side View (Stretched — Distance vs Elevation)"),
        dbc.CardBody(
            dcc.Graph(
                id="side-view-graph",
                config={
                    "displayModeBar": True,
                    "modeBarButtonsToRemove": ["toImage"],
                    "scrollZoom": True,
                },
                style={"height": "340px"},
            ),
            className="p-1",
        ),
    ])


def _top_view_card() -> dbc.Card:
    return dbc.Card([
        dbc.CardHeader("Top View (Plan — X / Y)"),
        dbc.CardBody(
            dcc.Graph(
                id="top-view-graph",
                config={
                    "displayModeBar": True,
                    "modeBarButtonsToRemove": ["toImage"],
                    "scrollZoom": True,
                },
                style={"height": "340px"},
            ),
            className="p-1",
        ),
    ])


def _placeholder_3d() -> dbc.Card:
    """Reserved slot for the 3D view (not yet implemented)."""
    return dbc.Card([
        dbc.CardHeader("3D View (Coming Soon)"),
        dbc.CardBody(
            html.Div(
                "3D rendering will be added here.",
                className="text-muted text-center py-4",
                id="3d-view-placeholder",
            ),
        ),
    ], className="mt-2", style={"opacity": "0.5"})


def _data_table_card() -> dbc.Card:
    from dash import dash_table

    return dbc.Card([
        dbc.CardHeader(
            dbc.Row([
                dbc.Col("Node Data Table", width="auto"),
                dbc.Col(
                    dbc.Button(
                        "Export CSV",
                        id="btn-export-csv",
                        color="outline-secondary",
                        size="sm",
                        n_clicks=0,
                    ),
                    width="auto",
                    className="ms-auto",
                ),
            ], align="center"),
        ),
        dbc.CardBody(
            dash_table.DataTable(
                id="data-table",
                columns=[
                    {"name": "id",     "id": "id",     "editable": False, "type": "numeric"},
                    {"name": "x (m)",  "id": "x",      "editable": True,  "type": "numeric"},
                    {"name": "y (m)",  "id": "y",      "editable": True,  "type": "numeric"},
                    {"name": "z (m)",  "id": "z",      "editable": True,  "type": "numeric"},
                    {"name": "strand", "id": "strand", "editable": False, "type": "numeric"},
                    {"name": "tags",   "id": "tags",   "editable": True,  "type": "text"},
                ],
                data=[],
                row_selectable="single",
                selected_rows=[],
                style_table={"overflowX": "auto", "maxHeight": "280px", "overflowY": "auto"},
                style_cell={
                    "fontFamily": "monospace",
                    "fontSize": "13px",
                    "padding": "4px 8px",
                    "textAlign": "right",
                },
                style_cell_conditional=[
                    {"if": {"column_id": "tags"}, "textAlign": "left"},
                ],
                style_header={"fontWeight": "bold", "textAlign": "right"},
                style_data_conditional=[
                    {
                        "if": {"state": "selected"},
                        "backgroundColor": "#fff3cd",
                        "border": "1px solid #ffc107",
                    },
                ],
                editable=True,
                sort_action="none",
                filter_action="none",
                page_action="none",
            ),
            className="p-1",
        ),
    ], className="mt-2")


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

app.layout = dbc.Container(
    fluid=True,
    children=[
        # ---- Hidden state stores ----
        dcc.Store(id="graph-state",    data=_initial_state, storage_type="memory"),
        dcc.Store(id="selected-node",  data=None,           storage_type="memory"),
        dcc.Store(id="edit-mode",      data="idle",         storage_type="memory"),
        dcc.Store(id="snap-state",     data=None,           storage_type="memory"),

        # Download component for CSV export
        dcc.Download(id="download-csv"),

        # ---- Header ----
        dbc.Row(
            dbc.Col(
                html.H4("Conveyor Layout Editor", className="mb-1 mt-3"),
                width=12,
            ),
        ),
        dbc.Row(
            dbc.Col(_stats_bar(), width=12),
        ),

        # ---- Control panel ----
        dbc.Row(
            dbc.Col(_control_panel(), width=12),
        ),

        # ---- Canvas views ----
        dbc.Row([
            dbc.Col(_side_view_card(), width=6),
            dbc.Col(_top_view_card(),  width=6),
        ], className="g-2"),

        # ---- 3D placeholder (reserved) ----
        dbc.Row(
            dbc.Col(_placeholder_3d(), width=12),
            className="g-2",
        ),

        # ---- Data table ----
        dbc.Row(
            dbc.Col(_data_table_card(), width=12),
            className="g-2 mb-3",
        ),
    ],
)

# ---------------------------------------------------------------------------
# Register callbacks (imported for side-effects)
# ---------------------------------------------------------------------------

import dash_app.views   # noqa: E402, F401  — registers view callbacks
import dash_app.editor  # noqa: E402, F401  — registers editing callbacks

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(
        host=CFG.app.host,
        port=CFG.app.port,
        debug=CFG.app.debug,
    )
