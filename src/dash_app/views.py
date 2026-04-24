"""View rendering callbacks — Side View, Top View, Stats Bar, and Data Table.

Each callback reads from graph-state (and optionally selected-node / snap-state)
and produces a pure Plotly figure or table rows.  No mutations happen here.

Adding V3 (3D view) later = adding one new @app.callback below, zero changes
to existing callbacks.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dash_table

from dash_app.app import app
from dash_app.config import CFG
from dash_app.state import compute_stats, dict_to_layout

# ---------------------------------------------------------------------------
# Colour / style shortcuts from config
# ---------------------------------------------------------------------------

_CARRY  = CFG.views.carry_colour
_RETURN = CFG.views.return_colour
_SEL    = CFG.views.selected_colour
_SNAP   = CFG.views.snap_colour
_MK     = CFG.views.marker_size

_LAYOUT_COMMON = dict(
    margin=dict(l=50, r=20, t=30, b=50),
    hovermode="closest",
    uirevision="conveyor",   # preserve pan/zoom across data updates
    plot_bgcolor="#ffffff",
    paper_bgcolor="#ffffff",
    showlegend=True,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)


# ---------------------------------------------------------------------------
# Helper: build marker colour arrays (highlights selected node)
# ---------------------------------------------------------------------------

def _node_colours(n_nodes: int, selected: int | None, base_colour: str) -> list[str]:
    colours = [base_colour] * n_nodes
    if selected is not None and 0 <= selected < n_nodes:
        colours[selected] = _SEL
    return colours


def _node_sizes(n_nodes: int, selected: int | None) -> list[int]:
    sizes = [_MK] * n_nodes
    if selected is not None and 0 <= selected < n_nodes:
        sizes[selected] = _MK + 6
    return sizes


# ---------------------------------------------------------------------------
# Helper: snap indicator annotation
# ---------------------------------------------------------------------------

def _snap_annotation(snap: dict | None) -> list[dict]:
    """Convert snap-state store value to a Plotly annotation list."""
    if snap is None:
        return []
    return [
        dict(
            x=snap["x"],
            y=snap["y"],
            xref="x",
            yref="y",
            text="",
            showarrow=False,
            bgcolor="rgba(0,0,0,0)",
            bordercolor=_SNAP,
            borderwidth=2,
            borderpad=6,
        )
    ]


# ---------------------------------------------------------------------------
# V1 — Side View (stretched: cumulative horizontal distance vs Z)
# ---------------------------------------------------------------------------

@app.callback(
    Output("side-view-graph", "figure"),
    Input("graph-state",   "data"),
    Input("selected-node", "data"),
    Input("snap-state",    "data"),
)
def render_side_view(
    graph_state: dict[str, Any],
    selected_node: int | None,
    snap_state: dict | None,
) -> go.Figure:
    layout = dict_to_layout(graph_state)
    profile = layout.unwrapped_xz_profile()  # (N+1, 2): [cumulative_dist, z]

    nodes = graph_state["nodes"]
    n = len(nodes)

    # --- Carry strand: nodes where strand == 0 ---
    carry_indices   = [i for i, nd in enumerate(nodes) if nd["strand"] == 0]
    return_indices  = [i for i, nd in enumerate(nodes) if nd["strand"] == 1]

    # Map node index → position in the profile array (profile has N+1 entries,
    # last point wraps; positions 0…N-1 correspond directly to nodes 0…N-1).
    carry_s  = [profile[i, 0] for i in carry_indices]
    carry_z  = [profile[i, 1] for i in carry_indices]
    return_s = [profile[i, 0] for i in return_indices]
    return_z = [profile[i, 1] for i in return_indices]

    # --- Full path polylines (closed loop: append the wrap-around point) ---
    # Full profile traces (carry + return combined as one polyline for the outline)
    fig = go.Figure()

    # Carry path line
    fig.add_trace(go.Scatter(
        x=[profile[i, 0] for i in carry_indices] + ([profile[carry_indices[0], 0]] if carry_indices else []),
        y=[profile[i, 1] for i in carry_indices] + ([profile[carry_indices[0], 1]] if carry_indices else []),
        mode="lines",
        name="Carry (path)",
        line=dict(color=_CARRY, width=2),
        hoverinfo="skip",
        showlegend=True,
    ))

    # Return path line
    fig.add_trace(go.Scatter(
        x=[profile[i, 0] for i in return_indices] + ([profile[return_indices[0], 0]] if return_indices else []),
        y=[profile[i, 1] for i in return_indices] + ([profile[return_indices[0], 1]] if return_indices else []),
        mode="lines",
        name="Return (path)",
        line=dict(color=_RETURN, width=2, dash="dash"),
        hoverinfo="skip",
        showlegend=True,
    ))

    # --- Carry node markers ---
    c_colours = _node_colours(len(carry_indices), None, _CARRY)
    c_sizes   = [_MK] * len(carry_indices)
    if selected_node is not None and selected_node in carry_indices:
        idx = carry_indices.index(selected_node)
        c_colours[idx] = _SEL
        c_sizes[idx] = _MK + 6

    c_hover = [
        f"Node {carry_indices[i]}<br>S={carry_s[i]:.1f} m  Z={carry_z[i]:.2f} m"
        + (f"<br>Tags: {','.join(nodes[carry_indices[i]]['tags'])}" if nodes[carry_indices[i]]["tags"] else "")
        for i in range(len(carry_indices))
    ]

    fig.add_trace(go.Scatter(
        x=carry_s,
        y=carry_z,
        mode="markers",
        name="Carry nodes",
        marker=dict(color=c_colours, size=c_sizes, line=dict(width=1, color="white")),
        customdata=carry_indices,
        hovertemplate="%{text}<extra></extra>",
        text=c_hover,
        showlegend=True,
    ))

    # --- Return node markers ---
    r_colours = [_RETURN] * len(return_indices)
    r_sizes   = [_MK] * len(return_indices)
    if selected_node is not None and selected_node in return_indices:
        idx = return_indices.index(selected_node)
        r_colours[idx] = _SEL
        r_sizes[idx] = _MK + 6

    r_hover = [
        f"Node {return_indices[i]}<br>S={return_s[i]:.1f} m  Z={return_z[i]:.2f} m"
        + (f"<br>Tags: {','.join(nodes[return_indices[i]]['tags'])}" if nodes[return_indices[i]]["tags"] else "")
        for i in range(len(return_indices))
    ]

    fig.add_trace(go.Scatter(
        x=return_s,
        y=return_z,
        mode="markers",
        name="Return nodes",
        marker=dict(color=r_colours, size=r_sizes, line=dict(width=1, color="white")),
        customdata=return_indices,
        hovertemplate="%{text}<extra></extra>",
        text=r_hover,
        showlegend=True,
    ))

    # --- Snap indicator ---
    annotations = _snap_annotation(snap_state)

    fig.update_layout(
        **_LAYOUT_COMMON,
        annotations=annotations,
        xaxis=dict(title="Cumulative horizontal distance (m)", showgrid=True, zeroline=False),
        yaxis=dict(title="Elevation Z (m)", showgrid=True, zeroline=False),
        title=None,
    )

    return fig


# ---------------------------------------------------------------------------
# V2 — Top View (X-Y plan)
# ---------------------------------------------------------------------------

@app.callback(
    Output("top-view-graph", "figure"),
    Input("graph-state",   "data"),
    Input("selected-node", "data"),
    Input("snap-state",    "data"),
)
def render_top_view(
    graph_state: dict[str, Any],
    selected_node: int | None,
    snap_state: dict | None,
) -> go.Figure:
    nodes = graph_state["nodes"]

    carry_nodes  = [nd for nd in nodes if nd["strand"] == 0]
    return_nodes = [nd for nd in nodes if nd["strand"] == 1]
    carry_idx    = [nd["id"] for nd in carry_nodes]
    return_idx   = [nd["id"] for nd in return_nodes]

    fig = go.Figure()

    # --- Carry path line ---
    cx = [nd["x"] for nd in carry_nodes]
    cy = [nd["y"] for nd in carry_nodes]
    # Close carry loop to first carry node
    if cx:
        cx_line = cx + [cx[0]]
        cy_line = cy + [cy[0]]
    else:
        cx_line, cy_line = cx, cy

    fig.add_trace(go.Scatter(
        x=cx_line, y=cy_line,
        mode="lines",
        name="Carry (path)",
        line=dict(color=_CARRY, width=2),
        hoverinfo="skip",
        showlegend=True,
    ))

    # --- Return path line ---
    rx = [nd["x"] for nd in return_nodes]
    ry = [nd["y"] for nd in return_nodes]
    if rx:
        rx_line = rx + [rx[0]]
        ry_line = ry + [ry[0]]
    else:
        rx_line, ry_line = rx, ry

    fig.add_trace(go.Scatter(
        x=rx_line, y=ry_line,
        mode="lines",
        name="Return (path)",
        line=dict(color=_RETURN, width=2, dash="dash"),
        hoverinfo="skip",
        showlegend=True,
    ))

    # --- Carry node markers ---
    c_colours = [_CARRY] * len(carry_nodes)
    c_sizes   = [_MK] * len(carry_nodes)
    if selected_node is not None and selected_node in carry_idx:
        i = carry_idx.index(selected_node)
        c_colours[i] = _SEL
        c_sizes[i] = _MK + 6

    c_hover = [
        f"Node {nd['id']}<br>X={nd['x']:.1f}  Y={nd['y']:.1f}  Z={nd['z']:.1f} m"
        + (f"<br>Tags: {','.join(nd['tags'])}" if nd["tags"] else "")
        for nd in carry_nodes
    ]

    fig.add_trace(go.Scatter(
        x=cx, y=cy,
        mode="markers",
        name="Carry nodes",
        marker=dict(color=c_colours, size=c_sizes, line=dict(width=1, color="white")),
        customdata=carry_idx,
        hovertemplate="%{text}<extra></extra>",
        text=c_hover,
        showlegend=True,
    ))

    # --- Return node markers ---
    r_colours = [_RETURN] * len(return_nodes)
    r_sizes   = [_MK] * len(return_nodes)
    if selected_node is not None and selected_node in return_idx:
        i = return_idx.index(selected_node)
        r_colours[i] = _SEL
        r_sizes[i] = _MK + 6

    r_hover = [
        f"Node {nd['id']}<br>X={nd['x']:.1f}  Y={nd['y']:.1f}  Z={nd['z']:.1f} m"
        + (f"<br>Tags: {','.join(nd['tags'])}" if nd["tags"] else "")
        for nd in return_nodes
    ]

    fig.add_trace(go.Scatter(
        x=rx, y=ry,
        mode="markers",
        name="Return nodes",
        marker=dict(color=r_colours, size=r_sizes, line=dict(width=1, color="white")),
        customdata=return_idx,
        hovertemplate="%{text}<extra></extra>",
        text=r_hover,
        showlegend=True,
    ))

    # --- Snap indicator ---
    annotations = _snap_annotation(snap_state)

    fig.update_layout(
        **_LAYOUT_COMMON,
        annotations=annotations,
        xaxis=dict(title="X (m)", showgrid=True, zeroline=False, scaleanchor="y", scaleratio=1),
        yaxis=dict(title="Y (m)", showgrid=True, zeroline=False),
        title=None,
    )

    return fig


# ---------------------------------------------------------------------------
# Stats bar
# ---------------------------------------------------------------------------

@app.callback(
    Output("stats-bar", "children"),
    Input("graph-state", "data"),
)
def update_stats(graph_state: dict[str, Any]) -> list:
    from dash import html
    s = compute_stats(graph_state)
    items = [
        ("Nodes", s["total_nodes"]),
        ("Carry", s["carry_nodes"]),
        ("Return", s["return_nodes"]),
        ("Belt length", f"{s['total_length_m']:.1f} m"),
        ("Elevation", f"{s['elevation_min_m']:.1f} … {s['elevation_max_m']:.1f} m"),
    ]
    return [
        html.Span([html.Strong(label + ": "), str(value)])
        for label, value in items
    ]


# ---------------------------------------------------------------------------
# Data Table — render from graph-state
# ---------------------------------------------------------------------------

@app.callback(
    Output("data-table", "data"),
    Output("data-table", "style_data_conditional"),
    Input("graph-state",   "data"),
    Input("selected-node", "data"),
)
def render_table(
    graph_state: dict[str, Any],
    selected_node: int | None,
) -> tuple[list[dict], list[dict]]:
    rows = [
        {
            "id":     nd["id"],
            "x":      round(nd["x"], 3),
            "y":      round(nd["y"], 3),
            "z":      round(nd["z"], 3),
            "strand": nd["strand"],
            "tags":   ";".join(nd.get("tags") or []),
        }
        for nd in graph_state["nodes"]
    ]

    # Highlight selected row
    style = [
        {
            "if": {"state": "selected"},
            "backgroundColor": "#fff3cd",
            "border": "1px solid #ffc107",
        }
    ]
    if selected_node is not None:
        style.append({
            "if": {"filter_query": f"{{id}} = {selected_node}"},
            "backgroundColor": "#fff3cd",
        })

    return rows, style
