""" anyplot.ai
network-basic: Basic Network Graph
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Prevent this file from shadowing the installed plotly package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]
del _here

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per layer in order of first appearance,
# cycling from the ninth layer on
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Compass bearings (degrees) of the layer clusters, not an even circle: first layer top,
# second left, third bottom, fourth lower-right, which keeps the upper-right quadrant clear
# for the legend. More layers than bearings spread evenly around the circle instead.
COMPASS_DEG = [100, 190, 260, 335]

# Columns: set these to your table's column names
SOURCE = "Package"  # role: source
TARGET = "Linked package"  # role: target
SOURCE_GROUP = "Package layer"  # role: source_group
TARGET_GROUP = "Linked package layer"  # role: target_group
SOURCE_TAG = "Package tag"  # role: extra
TARGET_TAG = "Linked package tag"  # role: extra

# Data: a software package dependency graph of a mid-sized monorepo, 20 packages in 4
# architectural layers, one row per dependency; replace this block with your own edge list,
# for example df = pd.read_csv("links.csv"). Each package carries its full name (used in the
# hover tooltip, and the name a reader would actually search the docs for) and a short tag
# shown on its marker: the full names run up to 18 characters, too long to fit all 20 as
# text outside the markers at this canvas size.
packages = {  # full name: (marker tag, layer)
    # Core (5 packages: low-level, widely depended upon)
    "core-utils": ("core", "Core"),
    "type-defs": ("types", "Core"),
    "config-loader": ("config", "Core"),
    "logger": ("logger", "Core"),
    "event-bus": ("events", "Core"),
    # Services (6 packages: API/backend layer)
    "http-client": ("http", "Services"),
    "auth-service": ("auth", "Services"),
    "cache-layer": ("cache", "Services"),
    "rate-limiter": ("rate", "Services"),
    "graphql-gateway": ("gql", "Services"),
    "webhook-dispatcher": ("hooks", "Services"),
    # UI Components (4 packages: frontend layer)
    "button-kit": ("button", "UI Components"),
    "form-fields": ("forms", "UI Components"),
    "chart-widgets": ("charts", "UI Components"),
    "layout-grid": ("grid", "UI Components"),
    # Tooling (5 packages: build/dev tooling)
    "build-cli": ("build", "Tooling"),
    "lint-rules": ("lint", "Tooling"),
    "test-runner": ("tests", "Tooling"),
    "bundler-plugin": ("bndl", "Tooling"),
    "release-bot": ("rel", "Tooling"),
}
links = [
    # Core: foundational packages depend on each other
    ("core-utils", "type-defs"),
    ("core-utils", "config-loader"),
    ("core-utils", "logger"),
    ("core-utils", "event-bus"),
    ("logger", "config-loader"),
    # Services: API layer internal dependencies
    ("http-client", "auth-service"),
    ("http-client", "cache-layer"),
    ("http-client", "rate-limiter"),
    ("auth-service", "graphql-gateway"),
    ("cache-layer", "graphql-gateway"),
    ("rate-limiter", "webhook-dispatcher"),
    ("graphql-gateway", "webhook-dispatcher"),
    # UI Components: frontend internal dependencies
    ("button-kit", "form-fields"),
    ("form-fields", "chart-widgets"),
    ("button-kit", "layout-grid"),
    # Tooling: dev tooling internal dependencies
    ("build-cli", "lint-rules"),
    ("build-cli", "test-runner"),
    ("build-cli", "bundler-plugin"),
    ("bundler-plugin", "release-bot"),
    # Cross-layer dependencies (core-utils is the most depended-upon package)
    ("core-utils", "http-client"),  # Services depend on core-utils
    ("core-utils", "button-kit"),  # UI depends on core-utils
    ("core-utils", "build-cli"),  # Tooling depends on core-utils
    ("event-bus", "graphql-gateway"),  # graphql-gateway subscribes to event-bus
    ("event-bus", "chart-widgets"),  # chart-widgets subscribes to event-bus
    ("type-defs", "form-fields"),  # form-fields depends on type-defs
    ("logger", "test-runner"),  # test-runner depends on logger
    ("http-client", "chart-widgets"),  # chart-widgets fetches data via http-client
]
df = pd.DataFrame(
    {
        SOURCE: [src for src, _ in links],
        TARGET: [tgt for _, tgt in links],
        SOURCE_GROUP: [packages[src][1] for src, _ in links],
        TARGET_GROUP: [packages[tgt][1] for _, tgt in links],
        SOURCE_TAG: [packages[src][0] for src, _ in links],
        TARGET_TAG: [packages[tgt][0] for _, tgt in links],
    }
)

# Plot: reads only df and the constants above
links_df = df.dropna(subset=[SOURCE, TARGET])  # a link without both ends cannot be drawn

# Nodes in order of first appearance, each with the layer and tag of the row it first appears in
node_layer_name, node_tag = {}, {}
for src, tgt, src_layer, tgt_layer, src_tag, tgt_tag in zip(
    links_df[SOURCE],
    links_df[TARGET],
    links_df[SOURCE_GROUP],
    links_df[TARGET_GROUP],
    links_df[SOURCE_TAG],
    links_df[TARGET_TAG],
    strict=True,
):
    node_layer_name.setdefault(src, src_layer)
    node_tag.setdefault(src, src_tag)
    node_layer_name.setdefault(tgt, tgt_layer)
    node_tag.setdefault(tgt, tgt_tag)
names = list(node_layer_name)
node_index = {name: i for i, name in enumerate(names)}
edges = [(node_index[src], node_index[tgt]) for src, tgt in zip(links_df[SOURCE], links_df[TARGET], strict=True)]
layers = list(dict.fromkeys(node_layer_name.values()))
layer_index = {layer: g for g, layer in enumerate(layers)}
node_layer = [layer_index[node_layer_name[name]] for name in names]

# Spring layout (fully deterministic, no RNG): nodes start clustered near their layer's
# compass position so Fruchterman-Reingold only has to refine local structure, not untangle
# an interleaved ring. This keeps the layers visually separated with the cross-layer
# bridges reading as clean long edges.
n = len(names)
n_groups = len(layers)
group_sizes = {g: node_layer.count(g) for g in range(n_groups)}
compass_deg = (
    COMPASS_DEG[:n_groups]
    if n_groups <= len(COMPASS_DEG)
    else np.linspace(COMPASS_DEG[0], COMPASS_DEG[0] + 360, n_groups, endpoint=False)
)
group_angles = np.radians(compass_deg)
group_centers = np.column_stack([np.cos(group_angles), np.sin(group_angles)]) * 1.3

group_counts = dict.fromkeys(range(n_groups), 0)
positions = np.zeros((n, 2))
for i, g in enumerate(node_layer):
    seat = group_counts[g]
    group_counts[g] += 1
    seat_angle = 2 * np.pi * seat / group_sizes[g] + 2.5  # offset keeps edges clear of unrelated nodes
    positions[i] = group_centers[g] + np.array([np.cos(seat_angle), np.sin(seat_angle)]) * 0.34

k = 0.6
for iteration in range(400):
    displacement = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force
    for src, tgt in edges:
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force
    cooling = 1 - iteration / 400
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.12 * cooling)

pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6)

# Node degrees (needed for both marker sizing and the declutter pass below)
degrees = [0] * n
for src, tgt in edges:
    degrees[src] += 1
    degrees[tgt] += 1

# Pixel-space declutter — the compass force-directed layout above gets the
# topology and cluster separation right but a tightly interconnected group
# (e.g. Services) can still leave node circles touching. Resolve that
# directly against the plot's actual pixel geometry before saving. Labels
# live *inside* the markers (see the node trace below), so the footprint
# here is just the marker circle — no separate label-width bookkeeping,
# and no need to ever rescale the layout afterward (a rescale would shrink
# node spacing without shrinking the fixed-px marker circles, silently
# reintroducing the exact overlap the declutter just resolved).
# Canvas is square (2400x2400 final) — a network graph has no preferred
# horizontal axis.
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 30, 20, 70, 30
PLOT_AREA_W = 600 - MARGIN_L - MARGIN_R
PLOT_W_PX, PLOT_H_PX = PLOT_AREA_W, 600 - MARGIN_T - MARGIN_B  # data units == output px
X_DOMAIN_END = PLOT_W_PX / PLOT_AREA_W

# Data coordinates ARE pixel coordinates in this plot area (1 data unit =
# 1 output px at width=600/height=600 before the final scale=4 upsample).
positions[:, 0] *= PLOT_W_PX
positions[:, 1] *= PLOT_H_PX
px_positions = positions

# Single source of truth for marker sizes — degree 1 gets a slightly larger
# floor so longer tags on small-degree nodes ('rate', 'bndl') have enough
# room inside the circle.
marker_sizes = [34 + degree * 8 for degree in degrees]
marker_r_px = np.array(marker_sizes, dtype=float) / 2
footprint_px = marker_r_px + 10  # small gap so circles never touch edge-to-edge

for _ in range(600):
    moved = False
    for i in range(n):
        for j in range(i + 1, n):
            diff = px_positions[i] - px_positions[j]
            dist = np.linalg.norm(diff)
            min_dist = footprint_px[i] + footprint_px[j]
            if dist < min_dist:
                moved = True
                direction = diff / dist if dist > 1e-6 else np.array([1.0, 0.0])
                push = (min_dist - dist) / 2 + 0.5
                px_positions[i] += direction * push
                px_positions[j] -= direction * push
    # Keep every node's own circle fully inside the plot box — clamp, don't
    # rescale, so marker radii stay valid.
    for i in range(n):
        px_positions[i, 0] = np.clip(px_positions[i, 0], footprint_px[i], PLOT_W_PX - footprint_px[i])
        px_positions[i, 1] = np.clip(px_positions[i, 1], footprint_px[i], PLOT_H_PX - footprint_px[i])
    if not moved:
        break

# Recenter the bounding box vertically within the plot area — the compass
# layout clusters most nodes above center (only the small UI group reaches
# the bottom extreme), which otherwise leaves the bottom quarter of the
# square empty. Translating (not rescaling) preserves the exact spacing the
# declutter pass just resolved, so no collisions are reintroduced.
top_extent = (px_positions[:, 1] + marker_r_px).max()
bottom_extent = (px_positions[:, 1] - marker_r_px).min()
px_positions[:, 1] += (PLOT_H_PX - top_extent - bottom_extent) / 2

positions = px_positions

# Edge trace
edge_x, edge_y = [], []
for src, tgt in edges:
    x0, y0 = positions[src]
    x1, y1 = positions[tgt]
    edge_x.extend([x0, x1, None])
    edge_y.extend([y0, y1, None])

edge_color = "rgba(80,80,80,0.30)" if THEME == "light" else "rgba(200,200,200,0.25)"
edge_trace = go.Scatter(
    x=edge_x, y=edge_y, mode="lines", line={"width": 2, "color": edge_color}, hoverinfo="none", showlegend=False
)


# Node traces — one per layer so the legend shows architectural layers.
# The marker text shows the short tag; the hover tooltip carries the
# full package name.
node_traces = []
for g, layer in enumerate(layers):
    members = [i for i in range(n) if node_layer[i] == g]

    # Build dependent list for rich hover tooltips (Plotly hovertemplate + customdata)
    customdata = []
    for i in members:
        nbrs = []
        for src, tgt in edges:
            if src == i:
                nbrs.append(names[tgt])
            elif tgt == i:
                nbrs.append(names[src])
        customdata.append([names[i], degrees[i], ", ".join(nbrs) if nbrs else "—"])

    node_traces.append(
        go.Scatter(
            x=[positions[i][0] for i in members],
            y=[positions[i][1] for i in members],
            mode="markers+text",
            marker={
                "size": [marker_sizes[i] for i in members],
                "color": IMPRINT_PALETTE[g % len(IMPRINT_PALETTE)],
                "opacity": 1,
                "line": {"width": 2, "color": PAGE_BG},
            },
            text=[node_tag[names[i]] for i in members],
            textposition="middle center",
            textfont={"size": 13, "color": "#FFFFFF", "family": "Arial, Helvetica, sans-serif"},
            customdata=customdata,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                f"Layer: {layer}<br>"
                "Connections: %{customdata[1]}<br>"
                "Connected to: %{customdata[2]}"
                "<extra></extra>"
            ),
            name=str(layer),
            legendgroup=str(layer),
        )
    )

# Figure
fig = go.Figure(data=[edge_trace, *node_traces])

fig.update_layout(
    autosize=False,
    title={
        "text": "network-basic · python · plotly · anyplot.ai",
        "font": {"size": 22, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    showlegend=True,
    legend={
        "title": {"text": "Package layer<br>(node size =<br>connections)", "font": {"size": 13, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 1.0,
        "y": 0.0,
        "xanchor": "right",
        "yanchor": "bottom",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    # The plot area spans the canvas width; the legend sits in its empty
    # lower-right corner.
    # Data coordinates equal output px 1:1 in this plot area (see the
    # declutter pass above), so the range is exactly [0, PLOT_*_PX] — no
    # padding needed, since the clamp step already keeps every node's own
    # circle fully inside that box.
    xaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "range": [0, PLOT_W_PX],
        "domain": [0, X_DOMAIN_END],
    },
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, PLOT_H_PX]},
    margin={"l": MARGIN_L, "r": MARGIN_R, "t": MARGIN_T, "b": MARGIN_B},
)

# Save
# Hard target: 2400 x 2400 (square — a network graph has no preferred
# horizontal axis). See prompts/library/plotly.md "Canvas — hard rule".
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
