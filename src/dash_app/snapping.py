"""Object snapping for the canvas views.

All snap computations work in **data coordinates** (meters), not pixels.
The caller is responsible for converting the snap threshold from pixels to
data units using the current axis ranges (available from Plotly relayoutData
or figure layout).

Snap targets:
  - Endpoint snap: existing node positions.
  - Midpoint snap: midpoints of each edge (optional, controlled by config).
"""

from __future__ import annotations

import math
from typing import Any, NamedTuple

from conveyor_graph import ConveyorLayout
from dash_app.config import CFG
from dash_app.state import dict_to_layout


class SnapTarget(NamedTuple):
    """A resolved snap target in data coordinates."""

    x: float
    y: float
    kind: str          # "endpoint" | "midpoint"
    node_index: int    # index of the node (or -1 for midpoints)
    edge_index: int    # index of the nearest edge (-1 for endpoint-only snap)


def _px_to_data_units(
    threshold_px: int,
    axis_range: tuple[float, float],
    axis_length_px: float,
) -> float:
    """Convert a pixel threshold to data-coordinate units for one axis."""
    span = abs(axis_range[1] - axis_range[0])
    if axis_length_px <= 0:
        return span * 0.02  # fallback: 2% of span
    return threshold_px * span / axis_length_px


def find_snap_target(
    cursor_x: float,
    cursor_y: float,
    graph_state: dict[str, Any],
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    plot_width_px: float = 600,
    plot_height_px: float = 400,
) -> SnapTarget | None:
    """Find the nearest snap target to the cursor in data coordinates.

    Returns None if no target is within the configured threshold.

    Parameters
    ----------
    cursor_x, cursor_y:
        Cursor position in data coordinates.
    graph_state:
        Current graph-state dict from dcc.Store.
    x_range, y_range:
        Current axis ranges from the Plotly figure layout.
    plot_width_px, plot_height_px:
        Approximate rendered size of the plot area in pixels.
        Used to convert the pixel threshold to data units.
    """
    threshold_x = _px_to_data_units(
        CFG.snapping.snap_threshold_px, x_range, plot_width_px
    )
    threshold_y = _px_to_data_units(
        CFG.snapping.snap_threshold_px, y_range, plot_height_px
    )
    # Use the looser of the two axes for a circular snap region
    threshold = max(threshold_x, threshold_y)

    layout = dict_to_layout(graph_state)
    nodes = layout.nodes

    best_dist = math.inf
    best_target: SnapTarget | None = None

    # --- Endpoint snap ---
    for i, node in enumerate(nodes):
        dist = math.hypot(node.x - cursor_x, node.y - cursor_y)
        if dist < threshold and dist < best_dist:
            best_dist = dist
            best_target = SnapTarget(
                x=node.x,
                y=node.y,
                kind="endpoint",
                node_index=i,
                edge_index=-1,
            )

    # --- Midpoint snap (optional) ---
    if CFG.snapping.snap_midpoints:
        n = len(nodes)
        for i in range(n):
            a = nodes[i]
            b = nodes[(i + 1) % n]
            mx = (a.x + b.x) / 2
            my = (a.y + b.y) / 2
            dist = math.hypot(mx - cursor_x, my - cursor_y)
            if dist < threshold and dist < best_dist:
                best_dist = dist
                best_target = SnapTarget(
                    x=mx,
                    y=my,
                    kind="midpoint",
                    node_index=-1,
                    edge_index=i,
                )

    return best_target


def closest_edge_to_point(
    click_x: float,
    click_y: float,
    layout: ConveyorLayout,
    strand: int | None = None,
) -> int:
    """Return the index of the edge whose midpoint is closest to (click_x, click_y).

    The edge index equals the index of its source node (edge i goes from
    node i to node (i+1) % N).  This is used to determine where to insert a
    new node: after node *edge_index* in the ordered list.
    """
    nodes = layout.nodes
    n = len(nodes)
    best_dist = math.inf
    best_edge = 0

    for i in range(n):
        a = nodes[i]
        b = nodes[(i + 1) % n]

        # Skip edges not on the requested strand.
        if strand is not None and a.strand != strand:
            continue

        # Project click onto the segment [a, b] and find the closest point.
        dx, dy = b.x - a.x, b.y - a.y
        seg_len_sq = dx * dx + dy * dy

        if seg_len_sq < 1e-12:
            # Degenerate edge (zero length) — use node position
            px, py = a.x, a.y
        else:
            t = ((click_x - a.x) * dx + (click_y - a.y) * dy) / seg_len_sq
            t = max(0.0, min(1.0, t))
            px = a.x + t * dx
            py = a.y + t * dy

        dist = math.hypot(px - click_x, py - click_y)
        if dist < best_dist:
            best_dist = dist
            best_edge = i

    return best_edge


def snap_or_raw(
    raw_x: float,
    raw_y: float,
    graph_state: dict[str, Any],
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    plot_width_px: float = 600,
    plot_height_px: float = 400,
) -> tuple[float, float]:
    """Return snapped coordinates if a snap target is found, else raw coordinates."""
    target = find_snap_target(
        raw_x, raw_y, graph_state, x_range, y_range, plot_width_px, plot_height_px
    )
    if target is not None:
        return target.x, target.y
    return raw_x, raw_y
