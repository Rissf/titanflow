# Hack Mining 2026 — Drawable Canvas System for Belt Conveyor Layouts

> **Challenge:** Build a web-based drawing and layout system for belt conveyors
> in 2D (side view + top view) and 3D, with object snapping, graph-backed data,
> and an editable data table.

---

## 1  What You Are Building

A **browser-based canvas** where users can:

1. **View** a belt conveyor layout in three coordinated views:
   - **Side view (2D, stretched)** — full conveyor length unrolled along one axis, elevation profile (Z) on the other.
   - **Top view (2D, orthographic)** — plan geometry in X–Y, no height correction.
   - **3D view** — perspective (switchable to orthographic top/side).
2. **Draw & edit** the layout interactively (at minimum: polylines with object snapping).
3. **Synchronize** the canvas with an editable **data table** (bidirectional: edit a cell → canvas updates, drag a point → table updates).
4. **Import** conveyor data from CSV (or Excel/DXF as stretch goals).

### Stretched Side View — What Does That Mean?

A belt conveyor can curve horizontally (in the top view). The side view must still show the **full conveyor length** along a single horizontal axis. This means:

- Horizontal distances are the **cumulative arc lengths** along the path, not straight-line X coordinates.
- Vertical (Z) changes are plotted faithfully as elevation.
- The result is a "stretched" or "unwrapped" profile — similar to unrolling a garden hose on the ground to measure it.

The starter code already computes this: see `ConveyorLayout.unwrapped_xz_profile()`.

---

## 2  The Starter Kit

```
hackathon/
├── pyproject.toml              # Python project, only dependency: numpy
├── src/conveyor_graph/
│   ├── __init__.py
│   ├── enums.py                # NodeTag
│   └── geometry.py             # ConveyorLayout, Node — the graph model
├── data/
│   ├── conveyor_simple.csv     # 12 nodes (carry + return), gentle slope
│   ├── conveyor_curved.csv     # 73 nodes, 4+ km real conveyor with horizontal curves
│   └── conveyor_simple.json    # Same simple data as node-link JSON
├── examples/
│   └── quickstart.py           # Load CSV → build graph → print properties
└── tests/
    └── test_geometry.py        # 16 passing tests
```

### Prerequisites

You need **Python 3.11 or newer**. Check with:

```bash
python --version
```

#### Option A — Using `uv` (recommended)

[uv](https://docs.astral.sh/uv/) is a fast Python package manager. Install it once:

```bash
# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then run anything with `uv run` — it handles virtual environments and dependencies automatically:

```bash
uv run --isolated python examples/quickstart.py
uv run --isolated --with pytest pytest tests/ -v
```

#### Option B — Using pip + venv

```bash
# Create a virtual environment
python -m venv .venv

# Activate it
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# Install dependencies
pip install numpy

# Run (set PYTHONPATH so Python finds the package)
# Windows PowerShell:
$env:PYTHONPATH="src"; python examples/quickstart.py
# macOS / Linux:
PYTHONPATH=src python examples/quickstart.py
```

#### Option C — Not using Python at all

If your team picks a different tech stack, you only need the CSV data files and the concepts from this README. No Python setup required.

#### Version Control

Use **git** from the start. Commit early, commit often. The repo is already initialized.

```bash
git add .
git commit -m "describe what changed"
```

#### IDE & Tooling

- Any editor or IDE works. Use what your team knows.
- **AI coding agents** are encouraged: GitHub Copilot (agent mode), Claude Code, Cursor AI, or similar. Prefer agentic workflows (the AI writes and runs code) over simple autocomplete.

### Quick Start

```bash
# With uv (see Prerequisites above)
uv run --isolated python examples/quickstart.py

# Without uv (after pip install numpy + activating venv)
# Windows PowerShell:
$env:PYTHONPATH="src"; python examples/quickstart.py
# macOS / Linux:
PYTHONPATH=src python examples/quickstart.py
```

### What the Starter Code Gives You

| Component | What it does | Where to find it |
|-----------|-------------|-----------------|
| `ConveyorLayout` | Takes a list of `Node` objects → builds incidence matrix, computes edge lengths & vectors | `src/conveyor_graph/geometry.py` |
| `Node` dataclass | Simple data holder: `x, y, z, strand, tags` with a `.coords()` helper | `src/conveyor_graph/geometry.py` |
| Incidence matrix | Graph topology: which node starts/ends each edge. Edge vectors derived from `coords.T @ B` | `.incidence_matrix` property |
| Adjacency & Laplacian | Standard graph matrices, useful for algorithms (shortest path, connectivity) | `.adjacency_matrix()`, `.laplacian_matrix()` |
| Carry/return helpers | Filter nodes by strand | `.carry_nodes()`, `.return_nodes()` |
| Unwrapped XZ profile | The "stretched side view" data, ready to plot | `.unwrapped_xz_profile()` |
| Node-link export | NetworkX-compatible JSON export | `.to_node_link()` |
| `NodeTag` enum | Domain vocabulary: `tail`, `head`, `feed`, `discharge`, `pulley`, `motor`, `takeup` | `src/conveyor_graph/enums.py` |

### What the Starter Code Does NOT Give You

- No UI / canvas / rendering — that is the challenge
- No DXF parsing
- No data table
- No object snapping
- No 3D rendering

---

## 3  Domain Primer — Belt Conveyors in 90 Seconds

A belt conveyor moves bulk material (ore, coal, salt, …) on a continuous loop of rubber belt:

```
        CARRY (material moves →)
  TAIL ──────────────────────────── HEAD
  pulley                             pulley + motor
        ←──────────────────────────
        RETURN (belt loops back)
```

- **Carry strand**: top run, material rides here from tail to head.
- **Return strand**: bottom run, empty belt loops back.
- **Nodes**: 3D coordinates that define the path. Each has a **strand** (carry=0, return=1) and optional **tags** (tail, head, motor, …).
- **Edges**: connections between consecutive nodes. The conveyor is a closed loop (last return node connects back to first carry node).

Real conveyors can be kilometers long, climb hills, and curve horizontally. The graph model captures all of this.

### The Three Views

```
 TOP VIEW (X-Y)                 SIDE VIEW (unwrapped distance vs Z)
 ┌─────────────┐                ┌───────────────────────────────┐
 │   ╭─curve─╮ │                │          ╱─────╲              │
 │  ╱        ╲ │                │        ╱         ╲            │
 │ ╱          ╲│                │      ╱             ╲          │
 │╱            │                │────╱                 ╲────────│
 │ TAIL    HEAD│                │ TAIL                     HEAD │
 └─────────────┘                └───────────────────────────────┘

 3D VIEW: combines both, rendered in perspective or orthographic.
```

### How Engineers Think About Belt Layouts

The key mental model is: **the belt follows a path. Some path points are pulleys.**

Users do not want to "draw belt lines and circles" or "manually define wrap angles". They want to:

1. **Define a belt path** as an ordered sequence of points (nodes in the graph).
2. **Upgrade** some points into pulleys (by assigning a diameter).
3. **Let the app compute** the belt geometry (tangent lines, wrap arcs, belt length).

This single idea resolves several design questions:

- **Level changes without pulleys** — just a Z change between two path points. No circle, no wrap.
- **Pulleys as special cases** — a pulley is a path point with a diameter, not a separate object type.
- **Stretched side view** — falls out naturally from cumulative path length (S) vs elevation (Z).
- **Free sketching** — users click to place points; the path is a polyline until they upgrade points.

#### Two Coordinate Spaces

| Space | Axes | Used by |
|-------|------|---------|
| **World space** | X, Y, Z (meters) | 3D view, top view |
| **Path space** | S (accumulated belt length), Z | Side view |

The side view is **not** a projection — it is Z plotted against unwrapped path length S. Curves in the top view become straight in the side view. The starter code already computes this (`unwrapped_xz_profile`).

#### UX Flow (Suggested)

1. User clicks to add path points → polyline forms automatically.
2. User right-clicks a point → "Convert to Pulley" → enters diameter.
3. App recomputes: tangent segments appear, wrap arcs render, side view updates, table updates.
4. Converting back removes the pulley — path becomes straight again. No data loss.

#### What the Solver May and Must Not Change

| Solver **may** recompute | Solver **must not** move |
|--------------------------|--------------------------|
| Tangent points, wrap arcs | Path point positions |
| Wrap angles | Pulley center positions |
| Belt length, path-space S | Path order |

Unless the user explicitly enables an "optimize" mode — that is a stretch goal.

> **For the hackathon**: implementing the polyline path + table sync is the must-have.
> The pulley-conversion solver (tangent geometry, wrap arcs) is a powerful stretch goal.

---

## 4  Data Formats

### CSV (primary import)

```csv
id,x,y,z,strand,tags
0,0.0,0.0,0.0,0,tail;feed
1,50.0,0.0,2.0,0,
2,150.0,30.0,8.0,0,
...
5,500.0,130.0,30.0,0,head;discharge;pulley;motor
6,500.0,130.0,28.0,1,pulley
...
11,0.0,0.0,-2.0,1,pulley;takeup
```

- Coordinates in **meters**.
- `strand`: 0 = carry, 1 = return.
- `tags`: semicolon-separated, from the `NodeTag` enum.

### Node-Link JSON (optional)

See `data/conveyor_simple.json` — compatible with NetworkX `node_link_data()` format.

---

## 5  Acceptance Criteria (Must-Have)

| # | Requirement | Hints |
|---|-------------|-------|
| **V1** | **2D Side View (stretched)**: display the full conveyor length as an unwrapped horizontal axis with Z profile. | Use `layout.unwrapped_xz_profile()` from the starter code. Plot with Plotly, Canvas API, SVG, or any library. |
| **V2** | **2D Top View (orthographic)**: plan geometry in X–Y. | Straight scatter/line plot of node x, y coordinates. |
| **V3** | **3D View**: perspective rendering, switchable to orthographic top/side. | three.js camera switching is well-documented. Plotly 3D scatter also works. |
| **D1** | **Drawing / editing**: at minimum, users can add, move, and delete nodes. Polyline editing. | Plotly shapes + `relayoutData` callbacks, or HTML Canvas mouse events, or a library like tldraw/Excalidraw. |
| **S1** | **Object snapping**: at least endpoint and midpoint snap with visual indicators. | Nearest-neighbor search on node coordinates. For speed: KD-Tree (`scipy.spatial.KDTree`). |
| **G1** | **Internal graph model + data table**: components as nodes, connections as edges. Live bidirectional sync between canvas and table. | The starter `ConveyorLayout` is your graph. Add a Dash `DataTable`, React table, or HTML `<table>` with event listeners. |
| **I1** | **Data import**: at least one end-to-end CSV import demo. | See `examples/quickstart.py` for CSV loading. |
| **R1** | **Runs in the browser** with Python integration (e.g. Dash) or as a standalone web app. | — |

---

## 6  Stretch Goals (Nice-to-Have)

- **Path Point → Pulley conversion**: right-click a node → assign diameter → app computes tangent segments and wrap arcs automatically. Converting back removes the pulley. (See §3 "How Engineers Think About Belt Layouts".)
- Magnetic auto-connect (snap new nodes to existing endpoints)
- Accelerated snapping via KD-Tree / R-Tree (KDBush, RBush in JS; `scipy.spatial` in Python)
- Undo / Redo
- Export: SVG, PNG, glTF
- DXF import: load a reference drawing as a background layer (`ezdxf` for Python)
- DXF layer control (visibility, color)
- Excel import

---

## 7  Track Suggestions (Freely Selectable)

You decide the tech stack. Here are two reference tracks for orientation:

### Track A — Web-First (React / three.js / Canvas)

- **2D editor**: Excalidraw, tldraw, or raw HTML Canvas / SVG.
- **3D view**: three.js with `OrthographicCamera` / `PerspectiveCamera` switching.
- **Object snapping**: KDBush or RBush for spatial indexing.
- **Data store**: JSON state, React context or Zustand.
- **Table**: any React table library (TanStack Table, AG Grid, …).

### Track B — Python-First (Dash / Plotly)

- **2D views**: Plotly `go.Scatter` / `go.Layout` with `shapes` and `annotations`. Mouse interaction via Dash callbacks and `relayoutData`.
- **3D view**: Plotly `go.Scatter3d`, or embed a three.js component via `dash-html-components`.
- **Table**: `dash.dash_table.DataTable` with editable cells.
- **DXF** (stretch): `ezdxf` for import, render parsed entities as Plotly shapes.

> **Note:** You are not limited to these tracks. Mix and match, use other languages (TypeScript, Rust+WASM, …), or start from scratch. The starter Python code is a foundation, not a constraint.

---

## 8  Architecture Hints

### Graph Model — Why an Incidence Matrix?

The incidence matrix `B` (shape: `n_nodes × n_edges`) encodes the directed graph:
- `B[i, j] = -1` → node `i` is the **start** of edge `j`
- `B[i, j] = +1` → node `i` is the **end** of edge `j`

All edge geometry comes from one matrix multiply: `deltas = coords.T @ B`.

This means:
- Adding a node = inserting a row in `B` and splitting a column.
- Deleting a node = removing a row and merging columns.
- Moving a node = changing a row in `coords` (edges recompute automatically).

### Bidirectional Sync Pattern

```
 ┌──────────┐       ┌──────────────┐       ┌──────────┐
 │  Canvas   │ ───→  │  Graph Model  │ ←───  │  Table   │
 │ (visual)  │ ←───  │ (nodes +      │ ───→  │ (data)   │
 │           │       │  incidence)   │       │          │
 └──────────┘       └──────────────┘       └──────────┘
```

The graph model is the **single source of truth**. Canvas and table are views.
When the user drags a point on the canvas → update node coordinates in the model → re-render table.
When the user edits a cell in the table → update node coordinates in the model → re-render canvas.

### Object Snapping — Simplest Approach

1. On mouse move, compute distance from cursor to all nodes and edge midpoints.
2. If distance < threshold, highlight the snap point (circle, crosshair, …).
3. On click, snap to the highlighted point instead of the raw cursor position.
4. For large datasets, replace the brute-force search with a KD-Tree.

---

## 9  Provided Materials

| Material | Location | Format | Notes |
|----------|----------|--------|-------|
| Starter code (graph model) | `src/conveyor_graph/` | Python | Graph model with incidence matrix |
| Sample conveyor (simple) | `data/conveyor_simple.csv` | CSV | 12 nodes, gentle slope |
| Sample conveyor (curved) | `data/conveyor_curved.csv` | CSV | 73 nodes, 4+ km, horizontal curves, elevation changes |
| Sample conveyor (node-link) | `data/conveyor_simple.json` | JSON | NetworkX-compatible node-link format |
| Quickstart script | `examples/quickstart.py` | Python | Load CSV → build graph → inspect |
| Tests | `tests/test_geometry.py` | pytest | 16 tests |

---

## 10  Evaluation Focus

| Criterion | Weight | Notes |
|-----------|--------|-------|
| Working prototype (must-haves met) | High | Does it run? Can you import data, see 3 views, edit, and snap? |
| Code quality & architecture | Medium | Clean separation of model / view. Tests. |
| UX & visual polish | Medium | Snap indicators, smooth interactions, intuitive controls. |
| Stretch goals delivered | Low | Bonus points, not required. |
| Presentation & demo | Medium | Live demo > slides. Show the workflow end-to-end. |

---

## 11  FAQ

**Q: Must I use Python?**
A: No. The starter code is Python + NumPy, but you can rewrite the graph model in any language. The concepts (incidence matrix, nodes, edges) transfer directly.

**Q: Must I use the starter code at all?**
A: No. It is provided to save you time on the graph model, but you can build from scratch.

**Q: How detailed should the snapping be?**
A: Start with endpoint snap. Midpoint is a stretch goal. A clear visual indicator (e.g., a highlighted circle at the snap point) matters more than the number of snap modes.

**Q: What if I can not finish all three views?**
A: Prioritize the **side view** (it is the most domain-specific and uses the unwrapped profile). Then top view, then 3D.

**Q: What is a "node-link JSON"?**
A: A JSON format with a `nodes` array and a `links` array (each link has `source` and `target`). It is the format used by NetworkX's `node_link_data()` / `node_link_graph()`. See `data/conveyor_simple.json`.

**Q: What is an incidence matrix?**
A: A matrix that describes a graph. Each column is an edge, each row is a node. A `−1` means "this edge starts here", a `+1` means "this edge ends here". It is a standard concept in graph theory — search for "incidence matrix directed graph" for tutorials.

**Q: I have never used NumPy. Is that a problem?**
A: The starter code uses NumPy internally, but you interact with it through simple Python objects (`Node` dataclass, plain lists). If you choose a different stack, you do not need NumPy at all.

**Q: How do I run the tests?**
A:
```bash
# With uv
uv run --isolated --with pytest pytest tests/ -v

# With pip
pip install pytest
PYTHONPATH=src pytest tests/ -v
```

**Q: Can I use AI coding agents (Copilot, Claude Code, Cursor AI, …)?**
A: Yes — and you should. Prefer agentic workflows where the AI writes, runs, and iterates on code. Use every tool at your disposal. The goal is a working prototype, not handwritten code.

---

*Good luck — and have fun building something you can actually draw on!*
