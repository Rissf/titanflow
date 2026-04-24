"""Editing callbacks — node selection, add, delete, table sync, CSV import/export, snapping.

All state mutations go through state.py helpers and write back to graph-state.
Views are re-rendered automatically by their own callbacks watching graph-state.
"""

from __future__ import annotations

import base64
from typing import Any

from dash import Input, Output, State, callback, ctx, no_update
from dash.exceptions import PreventUpdate

from dash_app.app import app
from dash_app.data_loader import nodes_to_csv_string, parse_csv_bytes
from dash_app.snapping import closest_edge_to_point, find_snap_target
from dash_app.state import (
    delete_node,
    dict_to_layout,
    insert_node_on_edge,
    layout_to_dict,
    update_node,
)


# ---------------------------------------------------------------------------
# 1. Combined canvas click handler — selection AND move-by-click
#
# Rules:
#   add-node mode  → ignored here (consumed by add_node callback)
#   click a node   → select it (highlight orange)
#   click empty    → if a node is selected: MOVE it to the click position
#                    top view  → update X, Y  (Z stays the same)
#                    side view → update Z only (X, Y stay the same;
#                                the side-view Y axis is elevation)
# ---------------------------------------------------------------------------

@app.callback(
    Output("selected-node",  "data"),
    Output("graph-state",    "data"),
    Output("mode-indicator", "children"),
    Input("side-view-graph", "clickData"),
    Input("top-view-graph",  "clickData"),
    State("edit-mode",       "data"),
    State("selected-node",   "data"),
    State("graph-state",     "data"),
    State("snap-state",      "data"),
    prevent_initial_call=True,
)
def handle_canvas_click(
    side_click: dict | None,
    top_click:  dict | None,
    edit_mode: str,
    selected_node: int | None,
    graph_state: dict[str, Any],
    snap_state: dict | None,
) -> tuple:
    """Handle all canvas clicks that are not in add-node mode."""
    if edit_mode == "add-node":
        raise PreventUpdate

    triggered = ctx.triggered_id
    click = side_click if triggered == "side-view-graph" else top_click
    if not click:
        raise PreventUpdate

    point = click["points"][0]
    node_idx = point.get("customdata")

    # --- Clicked directly on a node marker → select it ---
    if node_idx is not None:
        label = f"Node {node_idx} selected — click empty space in a view to move it"
        return int(node_idx), no_update, label

    # --- Clicked empty space and no node is selected → clear selection ---
    if selected_node is None:
        return None, no_update, "Mode: idle"

    # Selection can become stale after delete/import operations.
    if selected_node < 0 or selected_node >= len(graph_state.get("nodes", [])):
        return None, no_update, "Mode: idle"

    # --- Clicked empty space with a node selected → MOVE the node ---
    raw_x = float(point["x"])
    raw_y = float(point["y"])

    # Apply snap if available
    if snap_state is not None:
        snap_x = float(snap_state["x"])
        snap_y = float(snap_state["y"])
    else:
        snap_x, snap_y = raw_x, raw_y

    if triggered == "top-view-graph":
        # Top view: x-axis = X (m), y-axis = Y (m) — update X & Y, keep Z
        new_state = update_node(
            graph_state, selected_node,
            x=snap_x, y=snap_y,
        )
    else:
        # Side view: x-axis = cumulative distance, y-axis = Z (elevation)
        # Only update Z; X and Y are meaningless in stretched space
        new_state = update_node(
            graph_state, selected_node,
            z=snap_y,  # point["y"] is elevation in side view
        )

    return None, new_state, "Mode: idle"


# ---------------------------------------------------------------------------
# 2. Toggle Add-Node mode
# ---------------------------------------------------------------------------

@app.callback(
    Output("edit-mode",      "data"),
    Output("btn-add-node",   "color"),
    Output("mode-indicator", "children", allow_duplicate=True),
    Input("btn-add-node",    "n_clicks"),
    State("edit-mode",       "data"),
    prevent_initial_call=True,
)
def toggle_add_mode(n_clicks: int, edit_mode: str) -> tuple:
    if not n_clicks:
        raise PreventUpdate
    if edit_mode == "add-node":
        return "idle", "primary", "Mode: idle"
    return "add-node", "success", "Mode: click a view to add a node"


# ---------------------------------------------------------------------------
# 3. Add node on canvas click (fires when edit-mode == "add-node")
# ---------------------------------------------------------------------------

@app.callback(
    Output("graph-state",    "data",     allow_duplicate=True),
    Output("edit-mode",      "data",     allow_duplicate=True),
    Output("btn-add-node",   "color",    allow_duplicate=True),
    Output("mode-indicator", "children", allow_duplicate=True),
    Input("side-view-graph", "clickData"),
    Input("top-view-graph",  "clickData"),
    State("graph-state",     "data"),
    State("edit-mode",       "data"),
    State("snap-state",      "data"),
    State("side-view-graph", "figure"),
    State("top-view-graph",  "figure"),
    prevent_initial_call=True,
)
def add_node(
    side_click: dict | None,
    top_click:  dict | None,
    graph_state: dict[str, Any],
    edit_mode: str,
    snap_state: dict | None,
    side_figure: dict | None,
    top_figure:  dict | None,
) -> tuple:
    if edit_mode != "add-node":
        raise PreventUpdate

    triggered = ctx.triggered_id
    click = side_click if triggered == "side-view-graph" else top_click
    if not click:
        raise PreventUpdate

    point = click["points"][0]

    # Raw click position in data coordinates
    raw_x = float(point["x"])
    raw_y = float(point["y"])

    # If the click was on a node marker, use that node's coordinates exactly
    # (acts as endpoint snap without needing snap-state)
    node_idx_clicked = point.get("customdata")

    # Attempt snap using snap-state (set by hover callback)
    if snap_state is not None:
        click_x = float(snap_state["x"])
        click_y = float(snap_state["y"])
    elif node_idx_clicked is not None:
        nd = graph_state["nodes"][int(node_idx_clicked)]
        click_x, click_y = float(nd["x"]), float(nd["y"])
    else:
        click_x, click_y = raw_x, raw_y

    # Determine Z from clicked side-view Y (elevation) or from nearest node
    layout = dict_to_layout(graph_state)

    if triggered == "side-view-graph":
        # In side view: x-axis = cumulative distance, y-axis = Z
        new_z = float(point["y"])
        # Find closest edge by cumulative-distance axis (use raw_x as S coordinate)
        edge_idx = _closest_edge_by_s(raw_x, layout)
        # World X/Y: interpolate between the two edge nodes
        src = layout.nodes[edge_idx]
        tgt_idx = (edge_idx + 1) % len(layout.nodes)
        tgt = layout.nodes[tgt_idx]
        new_x = (src.x + tgt.x) / 2
        new_y = (src.y + tgt.y) / 2
    else:
        # In top view: x-axis = X, y-axis = Y
        new_x = click_x
        new_y = click_y
        edge_idx = closest_edge_to_point(new_x, new_y, layout)
        # Interpolate Z from the two edge nodes
        src = layout.nodes[edge_idx]
        tgt = layout.nodes[(edge_idx + 1) % len(layout.nodes)]
        new_z = (src.z + tgt.z) / 2

    new_state = insert_node_on_edge(graph_state, new_x, new_y, new_z, edge_idx)
    return new_state, "idle", "primary", "Mode: idle"


def _closest_edge_by_s(s_cursor: float, layout) -> int:
    """Find edge index by closest midpoint in cumulative-distance (S) space."""
    import math
    profile = layout.unwrapped_xz_profile()
    n = len(layout.nodes)
    best_dist = math.inf
    best_edge = 0
    for i in range(n):
        s_mid = (profile[i, 0] + profile[(i + 1) % (n + 1), 0]) / 2
        dist = abs(s_mid - s_cursor)
        if dist < best_dist:
            best_dist = dist
            best_edge = i
    return best_edge


# ---------------------------------------------------------------------------
# 4. Delete selected node
# ---------------------------------------------------------------------------

@app.callback(
    Output("graph-state",       "data",      allow_duplicate=True),
    Output("error-alert",       "children"),
    Output("error-alert",       "is_open"),
    Input("btn-delete-node",    "n_clicks"),
    State("graph-state",        "data"),
    State("selected-node",      "data"),
    prevent_initial_call=True,
)
def delete_selected_node(
    n_clicks: int,
    graph_state: dict[str, Any],
    selected_node: int | None,
) -> tuple:
    if not n_clicks or selected_node is None:
        raise PreventUpdate
    try:
        new_state = delete_node(graph_state, selected_node)
        return new_state, "", False
    except (ValueError, IndexError) as exc:
        return no_update, str(exc), True


# ---------------------------------------------------------------------------
# 5. Enable/disable Delete button based on selection
# ---------------------------------------------------------------------------

@app.callback(
    Output("btn-delete-node", "disabled"),
    Input("selected-node", "data"),
    State("graph-state", "data"),
    prevent_initial_call=False,
)
def toggle_delete_button(selected_node: int | None, graph_state: dict[str, Any]) -> bool:
    if selected_node is None:
        return True
    nodes = graph_state.get("nodes", []) if graph_state else []
    return not (0 <= int(selected_node) < len(nodes))


# ---------------------------------------------------------------------------
# 6. Table edit → graph-state
# ---------------------------------------------------------------------------

@app.callback(
    Output("graph-state",  "data",    allow_duplicate=True),
    Output("error-alert",  "children", allow_duplicate=True),
    Output("error-alert",  "is_open",  allow_duplicate=True),
    Input("data-table",    "data"),
    State("graph-state",   "data"),
    prevent_initial_call=True,
)
def table_to_graph(
    table_rows: list[dict],
    graph_state: dict[str, Any],
) -> tuple:
    """Sync table edits back to graph-state.

    Only numeric x/y/z and string tags are editable.
    We diff the table against the current graph-state and apply only changes.
    """
    if not table_rows:
        raise PreventUpdate

    current_nodes = graph_state["nodes"]
    # Guard: table and graph must be the same length (no structural changes via table)
    if len(table_rows) != len(current_nodes):
        raise PreventUpdate

    new_state = graph_state
    changed = False

    for row in table_rows:
        try:
            node_id = int(row["id"])
            current = current_nodes[node_id]

            new_x    = float(row["x"])
            new_y    = float(row["y"])
            new_z    = float(row["z"])
            raw_tags = str(row.get("tags") or "")
            new_tags = [t.strip() for t in raw_tags.split(";") if t.strip()]

            if (
                new_x != current["x"]
                or new_y != current["y"]
                or new_z != current["z"]
                or new_tags != list(current.get("tags") or [])
            ):
                new_state = update_node(
                    new_state, node_id, x=new_x, y=new_y, z=new_z, tags=new_tags
                )
                changed = True

        except (KeyError, ValueError, TypeError):
            continue

    if not changed:
        raise PreventUpdate

    return new_state, "", False


# ---------------------------------------------------------------------------
# 7. CSV upload → graph-state
# ---------------------------------------------------------------------------

@app.callback(
    Output("graph-state",  "data",    allow_duplicate=True),
    Output("error-alert",  "children", allow_duplicate=True),
    Output("error-alert",  "is_open",  allow_duplicate=True),
    Input("upload-csv",    "contents"),
    State("upload-csv",    "filename"),
    prevent_initial_call=True,
)
def upload_csv(contents: str | None, filename: str | None) -> tuple:
    if contents is None:
        raise PreventUpdate

    # contents is "data:<mime>;base64,<data>"
    try:
        _header, b64 = contents.split(",", 1)
        raw_bytes = base64.b64decode(b64)
        new_layout = parse_csv_bytes(raw_bytes)
        return layout_to_dict(new_layout), "", False
    except Exception as exc:
        return no_update, f"CSV import failed: {exc}", True


# ---------------------------------------------------------------------------
# 8. CSV export (Download)
# ---------------------------------------------------------------------------

@app.callback(
    Output("download-csv",   "data"),
    Input("btn-export-csv",  "n_clicks"),
    State("graph-state",     "data"),
    prevent_initial_call=True,
)
def export_csv(n_clicks: int, graph_state: dict[str, Any]) -> dict:
    if not n_clicks:
        raise PreventUpdate
    layout = dict_to_layout(graph_state)
    csv_str = nodes_to_csv_string(layout)
    return dict(content=csv_str, filename="conveyor_layout.csv", type="text/csv")


# ---------------------------------------------------------------------------
# 9. Snap indicator — update on hover
# ---------------------------------------------------------------------------

@app.callback(
    Output("snap-state", "data"),
    Input("side-view-graph", "hoverData"),
    Input("top-view-graph",  "hoverData"),
    State("graph-state",     "data"),
    State("side-view-graph", "figure"),
    State("top-view-graph",  "figure"),
)
def update_snap(
    side_hover: dict | None,
    top_hover:  dict | None,
    graph_state: dict[str, Any],
    side_fig: dict | None,
    top_fig:  dict | None,
) -> dict | None:
    triggered = ctx.triggered_id
    hover = side_hover if triggered == "side-view-graph" else top_hover
    fig   = side_fig   if triggered == "side-view-graph" else top_fig

    if not hover or not fig:
        return None

    point = hover["points"][0]
    cursor_x = float(point["x"])
    cursor_y = float(point["y"])

    # Extract axis ranges from the current figure layout
    try:
        layout_fig = fig["layout"]
        x_range = tuple(layout_fig["xaxis"]["range"])
        y_range = tuple(layout_fig["yaxis"]["range"])
    except (KeyError, TypeError):
        # Ranges not yet set (initial render) — use data extent as fallback
        nodes = graph_state["nodes"]
        xs = [nd["x"] for nd in nodes]
        ys = [nd["y"] for nd in nodes]
        x_range = (min(xs), max(xs))
        y_range = (min(ys), max(ys))

    # For side-view we snap in S-Z space, so pass hover coords as (x, y)
    target = find_snap_target(
        cursor_x, cursor_y, graph_state,
        x_range=x_range,
        y_range=y_range,
    )

    if target is None:
        return None

    return {"x": target.x, "y": target.y, "kind": target.kind}
