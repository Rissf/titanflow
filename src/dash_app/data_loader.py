"""CSV and JSON loading utilities for ConveyorLayout.

Wraps the pattern established in examples/quickstart.py.
The default dataset is driven by config.toml → [app] default_dataset.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from conveyor_graph import ConveyorLayout, Node
from dash_app.config import CFG


def load_csv(path: Path | str) -> list[Node]:
    """Parse a CSV file into an ordered list of Node objects.

    Expected columns: id, x, y, z, group, tags
    Tags are semicolon-separated (e.g. "tail;feed").
    """
    nodes: list[Node] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"x", "y", "z", "group"}
        if reader.fieldnames is None or not required.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"CSV is missing required columns. Expected at least: {required}"
            )
        for row in reader:
            raw_tags = row.get("tags", "") or ""
            tags = [t.strip() for t in raw_tags.split(";") if t.strip()]
            nodes.append(
                Node(
                    x=float(row["x"]),
                    y=float(row["y"]),
                    z=float(row["z"]),
                    strand=int(row["group"]),
                    tags=tags,
                )
            )
    return nodes


def load_layout_from_csv(path: Path | str | None = None) -> ConveyorLayout:
    """Load a ConveyorLayout from a CSV file.

    If *path* is None, uses the default dataset from config.toml.
    """
    resolved = Path(path) if path is not None else CFG.app.default_dataset
    nodes = load_csv(resolved)
    return ConveyorLayout(nodes)


def parse_csv_bytes(raw_bytes: bytes) -> ConveyorLayout:
    """Parse CSV content from raw bytes (e.g. from dcc.Upload).

    Raises ValueError with a descriptive message on bad input.
    """
    import io

    text = raw_bytes.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    required_base = {"x", "y", "z"}
    fieldnames = set(reader.fieldnames or [])
    has_strand = "strand" in fieldnames
    has_group = "group" in fieldnames

    if reader.fieldnames is None or not required_base.issubset(fieldnames) or not (has_strand or has_group):
        raise ValueError(
            "CSV is missing required columns. Expected x,y,z and either strand or group. "
            f"Got: {list(reader.fieldnames or [])}"
        )

    nodes: list[Node] = []
    for row in reader:
        raw_tags = row.get("tags", "") or ""
        tags = [t.strip() for t in raw_tags.split(";") if t.strip()]
        strand_value = row.get("strand") if has_strand else row.get("group")
        nodes.append(
            Node(
                x=float(row["x"]),
                y=float(row["y"]),
                z=float(row["z"]),
                strand=int(strand_value),
                tags=tags,
            )
        )

    if len(nodes) < 3:
        raise ValueError("A conveyor layout needs at least 3 nodes.")

    return ConveyorLayout(nodes)


def nodes_to_csv_string(layout: ConveyorLayout) -> str:
    """Serialize a layout back to CSV string for download."""
    import io

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["id", "x", "y", "z", "strand", "tags"])
    for i, n in enumerate(layout.nodes):
        writer.writerow([i, n.x, n.y, n.z, n.strand, ";".join(n.tags)])
    return out.getvalue()
