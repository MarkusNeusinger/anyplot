""" anyplot.ai
network-basic: Basic Network Graph
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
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
LABEL_FONT_SIZE = 12

# Columns: set these to your table's column names
SOURCE = "Package"  # role: source
TARGET = "Linked package"  # role: target
SOURCE_GROUP = "Package layer"  # role: source_group
TARGET_GROUP = "Linked package layer"  # role: target_group

# Data: a software package dependency graph of a mid-sized monorepo, 20 packages in 4
# architectural layers, one row per dependency; replace this block with your own edge list,
# for example df = pd.read_csv("links.csv").
packages = {  # package name: layer
    # Core (5 packages: low-level, widely depended upon)
    "core-utils": "Core",
    "type-defs": "Core",
    "config-loader": "Core",
    "logger": "Core",
    "event-bus": "Core",
    # Services (6 packages: API/backend layer)
    "http-client": "Services",
    "auth-service": "Services",
    "cache-layer": "Services",
    "rate-limiter": "Services",
    "graphql-gateway": "Services",
    "webhook-dispatcher": "Services",
    # UI Components (4 packages: frontend layer)
    "button-kit": "UI Components",
    "form-fields": "UI Components",
    "chart-widgets": "UI Components",
    "layout-grid": "UI Components",
    # Tooling (5 packages: build/dev tooling)
    "build-cli": "Tooling",
    "lint-rules": "Tooling",
    "test-runner": "Tooling",
    "bundler-plugin": "Tooling",
    "release-bot": "Tooling",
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
        SOURCE_GROUP: [packages[src] for src, _ in links],
        TARGET_GROUP: [packages[tgt] for _, tgt in links],
    }
)

# Plot: reads only df and the constants above
links_df = df.dropna(subset=[SOURCE, TARGET])  # a link without both ends cannot be drawn

# Nodes in order of first appearance, each with the layer of the row it first appears in
node_layer_name = {}
for src, tgt, src_layer, tgt_layer in zip(
    links_df[SOURCE], links_df[TARGET], links_df[SOURCE_GROUP], links_df[TARGET_GROUP], strict=True
):
    node_layer_name.setdefault(src, src_layer)
    node_layer_name.setdefault(tgt, tgt_layer)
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

# Node degrees (marker sizing and the declutter footprint)
degrees = [0] * n
for src, tgt in edges:
    degrees[src] += 1
    degrees[tgt] += 1

# Square canvas (2400x2400 final): a network graph has no preferred horizontal axis.
# Data coordinates equal output px 1:1 in the plot area (600x600 before scale=4), so the
# declutter below works against the real pixel geometry of markers and labels.
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 20, 20, 70, 20
PLOT_W_PX, PLOT_H_PX = 600 - MARGIN_L - MARGIN_R, 600 - MARGIN_T - MARGIN_B
positions[:, 0] *= PLOT_W_PX
positions[:, 1] *= PLOT_H_PX

marker_sizes = [14 + degree * 5 for degree in degrees]
marker_r_px = np.array(marker_sizes, dtype=float) / 2

# Each node's footprint is a box holding its circle and the name printed below it
# (Arial averages about 0.56 em per character).
label_w_px = np.array([len(str(name)) * LABEL_FONT_SIZE * 0.56 for name in names])
label_h_px = LABEL_FONT_SIZE * 1.3
half_w = np.maximum(marker_r_px, label_w_px / 2) + 4
box_top = marker_r_px + 3  # above the node center
box_bottom = marker_r_px + label_h_px + 4  # below the node center

for _ in range(800):
    moved = False
    for i in range(n):
        for j in range(i + 1, n):
            dx = positions[i, 0] - positions[j, 0]
            dy = positions[i, 1] - positions[j, 1]
            overlap_x = half_w[i] + half_w[j] - abs(dx)
            # Vertical extents: [y - bottom, y + top]
            overlap_y = min(positions[i, 1] + box_top[i], positions[j, 1] + box_top[j]) - max(
                positions[i, 1] - box_bottom[i], positions[j, 1] - box_bottom[j]
            )
            if overlap_x > 0 and overlap_y > 0:
                moved = True
                if overlap_x < overlap_y:
                    shift = (overlap_x / 2 + 0.5) * (1 if dx >= 0 else -1)
                    positions[i, 0] += shift
                    positions[j, 0] -= shift
                else:
                    shift = (overlap_y / 2 + 0.5) * (1 if dy >= 0 else -1)
                    positions[i, 1] += shift
                    positions[j, 1] -= shift
    # Keep every footprint inside the plot box: clamp, never rescale, so spacing stays valid
    positions[:, 0] = np.clip(positions[:, 0], half_w, PLOT_W_PX - half_w)
    positions[:, 1] = np.clip(positions[:, 1], box_bottom, PLOT_H_PX - box_top)
    if not moved:
        break

# Recenter the drawing in the plot area (translation only, so no collisions return)
left, right = (positions[:, 0] - half_w).min(), (positions[:, 0] + half_w).max()
bottom, top = (positions[:, 1] - box_bottom).min(), (positions[:, 1] + box_top).max()
positions[:, 0] += (PLOT_W_PX - right - left) / 2
positions[:, 1] += (PLOT_H_PX - top - bottom) / 2

# Edge trace: one None-separated line trace for all links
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

# Node traces: one per layer so the legend shows architectural layers; each node's name is
# printed below it in theme ink, which reads on the page in both themes whatever the fill
node_traces = []
for g, layer in enumerate(layers):
    members = [i for i in range(n) if node_layer[i] == g]

    # Neighbour list per node for the hover tooltip (hovertemplate + customdata)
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
            text=[str(names[i]) for i in members],
            textposition="bottom center",
            textfont={
                "size": LABEL_FONT_SIZE,
                "color": INK,
                "family": "Arial, Helvetica, sans-serif",
                # page-coloured halo keeps each name clear of the edges that pass behind it
                "shadow": ", ".join([f"0 0 2px {PAGE_BG}"] * 4),
            },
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
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, PLOT_W_PX]},
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, PLOT_H_PX]},
    margin={"l": MARGIN_L, "r": MARGIN_R, "t": MARGIN_T, "b": MARGIN_B},
)

# Save: 2400 x 2400 (see prompts/library/plotly.md "Canvas — hard rule")
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
