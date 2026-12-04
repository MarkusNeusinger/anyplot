"""anyplot.ai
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Node label colors, fixed per theme-independent fill: the page-light and page-dark inks
LABEL_LIGHT = "#FAF8F1"
LABEL_DARK = "#1A1A17"

# Columns: set these to your table's column names
SOURCE = "Package"  # role: source
TARGET = "Depends on"  # role: target
SOURCE_GROUP = "Package layer"  # role: source_group
TARGET_GROUP = "Layer of dependency"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Software dependency graph of a mid-sized monorepo: 20 packages in 4 layers, one row per edge.
layer_of = {
    **dict.fromkeys(["core-utils", "type-defs", "config-loader", "logger", "event-bus"], "Core"),
    **dict.fromkeys(
        ["http-client", "auth-service", "cache-layer", "rate-limiter", "graphql-gateway", "webhook-dispatcher"],
        "Services",
    ),
    **dict.fromkeys(["button-kit", "form-fields", "chart-widgets", "layout-grid"], "UI Components"),
    **dict.fromkeys(["build-cli", "lint-rules", "test-runner", "bundler-plugin", "release-bot"], "Tooling"),
}
dependencies = [
    # Core: foundational packages depend on each other
    ("core-utils", "type-defs"),
    ("core-utils", "config-loader"),
    ("core-utils", "logger"),
    ("core-utils", "event-bus"),
    ("logger", "config-loader"),
    # Services: API layer
    ("http-client", "auth-service"),
    ("http-client", "cache-layer"),
    ("http-client", "rate-limiter"),
    ("auth-service", "graphql-gateway"),
    ("cache-layer", "graphql-gateway"),
    ("rate-limiter", "webhook-dispatcher"),
    ("graphql-gateway", "webhook-dispatcher"),
    # UI components: frontend layer
    ("button-kit", "form-fields"),
    ("button-kit", "layout-grid"),
    ("form-fields", "chart-widgets"),
    # Tooling: build and dev tools
    ("build-cli", "lint-rules"),
    ("build-cli", "test-runner"),
    ("build-cli", "bundler-plugin"),
    ("bundler-plugin", "release-bot"),
    # Cross-layer dependencies (core-utils is the most depended-upon package)
    ("core-utils", "http-client"),
    ("core-utils", "button-kit"),
    ("core-utils", "build-cli"),
    ("event-bus", "graphql-gateway"),
    ("event-bus", "chart-widgets"),
    ("type-defs", "form-fields"),
    ("logger", "test-runner"),
    ("http-client", "chart-widgets"),
]
df = pd.DataFrame(dependencies, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(layer_of)
df[TARGET_GROUP] = df[TARGET].map(layer_of)

# Plot: reads only df and the constants above
# Nodes and groups in order of first appearance in the edge list
node_names = [str(name) for name in dict.fromkeys(df[[SOURCE, TARGET]].to_numpy().ravel())]
df = df.astype({SOURCE: str, TARGET: str})
node_group = dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)) | dict(zip(df[TARGET], df[TARGET_GROUP], strict=True))
groups = list(dict.fromkeys(node_group[name] for name in node_names))
n = len(node_names)
index = {name: i for i, name in enumerate(node_names)}
edge_idx = [(index[s], index[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]
degree = np.zeros(n, dtype=int)
for src, tgt in edge_idx:
    degree[src] += 1
    degree[tgt] += 1

# Spring layout: nodes start clustered at their group's compass position so that
# Fruchterman-Reingold only refines local structure instead of untangling a ring.
group_angles = np.radians(120 + 360 * np.arange(len(groups)) / len(groups))
group_centers = np.column_stack([np.cos(group_angles), np.sin(group_angles)]) * 1.3
positions = np.zeros((n, 2))
for g, group in enumerate(groups):
    members = [i for i, name in enumerate(node_names) if node_group[name] == group]
    for seat, i in enumerate(members):
        seat_angle = 2 * np.pi * seat / len(members) + 2.5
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
    for src, tgt in edge_idx:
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

positions = (positions - positions.min(axis=0)) / (positions.max(axis=0) - positions.min(axis=0) + 1e-6)

# Canvas is square (2400x2400 final): a network has no preferred horizontal axis.
# Data units equal output pixels at width=600 / height=600 before the scale=4 upsample,
# so node circles can be separated against their real pixel footprint.
CANVAS = 600
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 30, 20, 70, 30
PLOT_W_PX = CANVAS - MARGIN_L - MARGIN_R
PLOT_H_PX = CANVAS - MARGIN_T - MARGIN_B
positions[:, 0] *= PLOT_W_PX
positions[:, 1] *= PLOT_H_PX

# Marker size encodes the degree; the circle itself is the footprint of the declutter pass
marker_size = 46 + degree * 8
marker_r_px = marker_size / 2
footprint_px = marker_r_px + 10  # gap so circles never touch

for _ in range(600):
    moved = False
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = np.linalg.norm(diff)
            min_dist = footprint_px[i] + footprint_px[j]
            if dist < min_dist:
                moved = True
                direction = diff / dist if dist > 1e-6 else np.array([1.0, 0.0])
                push = (min_dist - dist) / 2 + 0.5
                positions[i] += direction * push
                positions[j] -= direction * push
    # Clamp, never rescale, so every circle stays fully inside the plot box
    for i in range(n):
        positions[i, 0] = np.clip(positions[i, 0], footprint_px[i], PLOT_W_PX - footprint_px[i])
        positions[i, 1] = np.clip(positions[i, 1], footprint_px[i], PLOT_H_PX - footprint_px[i])
    if not moved:
        break

# Center the bounding box vertically by translation, which keeps the resolved spacing
top_extent = (positions[:, 1] + marker_r_px).max()
bottom_extent = (positions[:, 1] - marker_r_px).min()
positions[:, 1] += (PLOT_H_PX - top_extent - bottom_extent) / 2

# Edges as one None-separated trace
edge_x, edge_y = [], []
for src, tgt in edge_idx:
    edge_x.extend([positions[src, 0], positions[tgt, 0], None])
    edge_y.extend([positions[src, 1], positions[tgt, 1], None])
edge_color = "rgba(80,80,80,0.30)" if THEME == "light" else "rgba(200,200,200,0.25)"
edge_trace = go.Scatter(
    x=edge_x, y=edge_y, mode="lines", line={"width": 2, "color": edge_color}, hoverinfo="none", showlegend=False
)


def label_color(fill):
    """Return the node label color (light or dark ink) with the higher contrast against the fill."""

    def luminance(hex_color):
        channels = [int(hex_color[c : c + 2], 16) / 255 for c in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    lum = luminance(fill)
    light_contrast = (luminance(LABEL_LIGHT) + 0.05) / (lum + 0.05)
    dark_contrast = (lum + 0.05) / (luminance(LABEL_DARK) + 0.05)
    return LABEL_LIGHT if light_contrast >= dark_contrast else LABEL_DARK


# One node trace per group so the legend lists the layers; the marker shows the first
# word of the package name, the hover tooltip the full name and its neighbours.
node_traces = []
for g, group in enumerate(groups):
    members = [i for i, name in enumerate(node_names) if node_group[name] == group]
    customdata = []
    for i in members:
        neighbours = [node_names[t if s == i else s] for s, t in edge_idx if i in (s, t)]
        customdata.append([node_names[i], degree[i], ", ".join(neighbours)])
    node_traces.append(
        go.Scatter(
            x=positions[members, 0],
            y=positions[members, 1],
            mode="markers+text",
            marker={
                "size": marker_size[members],
                "color": IMPRINT_PALETTE[g % len(IMPRINT_PALETTE)],
                "opacity": 1,
                "line": {"width": 2, "color": PAGE_BG},
            },
            text=[node_names[i].split("-")[0] for i in members],
            textposition="middle center",
            textfont={
                "size": 12,
                "color": label_color(IMPRINT_PALETTE[g % len(IMPRINT_PALETTE)]),
                "family": "Arial, Helvetica, sans-serif",
            },
            customdata=customdata,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                f"{SOURCE_GROUP}: {group}<br>"
                "Connections: %{customdata[1]}<br>"
                "Connected to: %{customdata[2]}"
                "<extra></extra>"
            ),
            name=group,
            legendgroup=group,
        )
    )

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
        "title": {"text": f"{SOURCE_GROUP}<br>(node size =<br>connections)", "font": {"size": 13, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.0,
        "y": 1.0,
        "xanchor": "left",
        "yanchor": "top",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, PLOT_W_PX]},
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, PLOT_H_PX]},
    margin={"l": MARGIN_L, "r": MARGIN_R, "t": MARGIN_T, "b": MARGIN_B},
)

# Save: 2400 x 2400 (square), see prompts/library/plotly.md "Canvas"
fig.write_image(f"plot-{THEME}.png", width=CANVAS, height=CANVAS, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
