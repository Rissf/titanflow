"""Graph model serialization, deserialization, and mutation helpers.

The Dash app stores the entire conveyor state as a JSON-serializable dict
(node-link format). All mutations return a new dict — no in-place changes —
so Dash can detect the change and trigger callbacks.

Node-link format:
{
    "nodes": [{"id": 0, "x": …, "y": …, "z": …, "strand": 0, "tags": […]}, …],
    "links": [{"source": 0, "target": 1}, …]
}
"""

from __future__ import annotations

import copy
from typing import Any

from conveyor_graph import ConveyorLayout, Node


# ---------------------------------------------------------------------------
# Serialisation
# ---------------------------------------------------------------------------

def layout_to_dict(layout: ConveyorLayout) -> dict[str, Any]:
    """Serialize a ConveyorLayout to a JSON-safe dict (node-link format)."""
    return layout.to_node_link()


def dict_to_layout(data: dict[str, Any]) -> ConveyorLayout:
    """Deserialize a node-link dict back to a ConveyorLayout."""
    nodes = [
        Node(
            x=float(n["x"]),
            y=float(n["y"]),
            z=float(n["z"]),
            strand=int(n["strand"]),
            tags=list(n.get("tags") or []),
        )
        for n in data["nodes"]
    ]
    return ConveyorLayout(nodes)


# ---------------------------------------------------------------------------
# Node mutations  (all return a *new* dict)
# ---------------------------------------------------------------------------

def insert_node_on_edge(
    data: dict[str, Any],
    new_x: float,
    new_y: float,
    new_z: float,
    edge_index: int,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Insert a new node after *edge_index* in the node list.

    The new node inherits the strand value of the edge's source node.
    The closed-loop links are rebuilt from scratch after insertion.

    Parameters
    ----------
    data:
        Current graph-state dict.
    new_x, new_y, new_z:
        World-space coordinates of the new node.
    edge_index:
        Index of the edge (= index of its source node) after which the
        new node is inserted.  Valid range: 0 … N-1.
    """
    data = copy.deepcopy(data)
    nodes = data["nodes"]

    source_strand = nodes[edge_index]["strand"]

    new_node = {
        "id": -1,  # re-assigned below
        "x": new_x,
        "y": new_y,
        "z": new_z,
        "strand": source_strand,
        "tags": list(tags) if tags else [],
    }

    # Insert after edge_index (between edge_index and edge_index+1)
    insert_pos = edge_index + 1
    nodes.insert(insert_pos, new_node)

    # Re-assign sequential ids and rebuild closed-loop links
    for i, n in enumerate(nodes):
        n["id"] = i
    n_nodes = len(nodes)
    data["links"] = [
        {"source": i, "target": (i + 1) % n_nodes} for i in range(n_nodes)
    ]

    return data


def delete_node(data: dict[str, Any], node_index: int) -> dict[str, Any]:
    """Remove the node at *node_index* from the graph.

    Raises ValueError if the resulting graph would have fewer than 3 nodes.
    """
    nodes = data["nodes"]
    if len(nodes) <= 3:
        raise ValueError("Cannot delete node: a conveyor layout needs at least 3 nodes.")
    if node_index < 0 or node_index >= len(nodes):
        raise IndexError(f"node_index {node_index} out of range (0…{len(nodes)-1}).")

    data = copy.deepcopy(data)
    nodes = data["nodes"]
    nodes.pop(node_index)

    # Re-assign sequential ids and rebuild closed-loop links
    for i, n in enumerate(nodes):
        n["id"] = i
    n_nodes = len(nodes)
    data["links"] = [
        {"source": i, "target": (i + 1) % n_nodes} for i in range(n_nodes)
    ]

    return data


def update_node(
    data: dict[str, Any],
    node_index: int,
    *,
    x: float | None = None,
    y: float | None = None,
    z: float | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Update editable fields of a single node.  Returns a new dict."""
    data = copy.deepcopy(data)
    n = data["nodes"][node_index]
    if x is not None:
        n["x"] = x
    if y is not None:
        n["y"] = y
    if z is not None:
        n["z"] = z
    if tags is not None:
        n["tags"] = tags
    return data


# ---------------------------------------------------------------------------
# Graph statistics (for the header display)
# ---------------------------------------------------------------------------

def compute_stats(data: dict[str, Any]) -> dict[str, Any]:
    """Return a dict of human-readable stats for the header panel."""
    layout = dict_to_layout(data)
    lengths = layout.edge_lengths()
    zs = [n["z"] for n in data["nodes"]]
    carry = sum(1 for n in data["nodes"] if n["strand"] == 0)
    return {
        "total_nodes": len(data["nodes"]),
        "carry_nodes": carry,
        "return_nodes": len(data["nodes"]) - carry,
        "total_length_m": float(lengths.sum()),
        "elevation_min_m": float(min(zs)),
        "elevation_max_m": float(max(zs)),
    }
