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

# Imprint palette: all eight positions, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def label_ink(fill):
    """Dark ink on light fills, white on dark fills, by relative luminance."""
    channels = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#1A1A17" if (luminance + 0.05) / 0.06 > 1.05 / (luminance + 0.05) else "#FFFFFF"


# Columns: set these to your table's column names
SOURCE = "Package"  # role: source
TARGET = "Depends on"  # role: target
SOURCE_GROUP = "Package layer"  # role: source_group
TARGET_GROUP = "Dependency layer"  # role: target_group

# Data: software package dependency graph of a mid-sized monorepo, one row per
# dependency edge; each package is labeled by its short name. Replace with your
# own edge list, for example df = pd.read_csv("edges.csv")
df = pd.DataFrame(
    [
        ("core", "types", "Core", "Core"),
        ("core", "config", "Core", "Core"),
        ("core", "logger", "Core", "Core"),
        ("core", "events", "Core", "Core"),
        ("logger", "config", "Core", "Core"),
        ("http", "auth", "Services", "Services"),
        ("http", "cache", "Services", "Services"),
        ("http", "rate", "Services", "Services"),
        ("auth", "gql", "Services", "Services"),
        ("cache", "gql", "Services", "Services"),
        ("rate", "hooks", "Services", "Services"),
        ("gql", "hooks", "Services", "Services"),
        ("button", "forms", "UI Components", "UI Components"),
        ("button", "grid", "UI Components", "UI Components"),
        ("forms", "charts", "UI Components", "UI Components"),
        ("build", "lint", "Tooling", "Tooling"),
        ("build", "tests", "Tooling", "Tooling"),
        ("build", "bndl", "Tooling", "Tooling"),
        ("bndl", "rel", "Tooling", "Tooling"),
        ("core", "http", "Core", "Services"),
        ("core", "button", "Core", "UI Components"),
        ("core", "build", "Core", "Tooling"),
        ("events", "gql", "Core", "Services"),
        ("events", "charts", "Core", "UI Components"),
        ("types", "forms", "Core", "UI Components"),
        ("logger", "tests", "Core", "Tooling"),
        ("http", "charts", "Services", "UI Components"),
    ],
    columns=[SOURCE, TARGET, SOURCE_GROUP, TARGET_GROUP],
)

# Plot
# Nodes: the distinct values of source and target, in order of first appearance
node_names = list(dict.fromkeys(np.ravel(df[[SOURCE, TARGET]].to_numpy())))
node_group = {
    **dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)),
    **dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)),
}
groups = list(dict.fromkeys(node_group[name] for name in node_names))
n = len(node_names)
n_groups = len(groups)
index = {name: i for i, name in enumerate(node_names)}
edges = [(index[s], index[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]
degree = np.zeros(n, dtype=int)
for src, tgt in edges:
    degree[src] += 1
    degree[tgt] += 1

# Spring layout: nodes start near their group's compass seat so
# Fruchterman-Reingold only refines local structure and the layers stay apart.
group_sizes = {g: sum(1 for name in node_names if node_group[name] == g) for g in groups}
group_angles = np.radians(100 + 360 * np.arange(n_groups) / n_groups)
group_centers = dict(zip(groups, np.column_stack([np.cos(group_angles), np.sin(group_angles)]) * 1.3, strict=True))

group_counts = dict.fromkeys(groups, 0)
positions = np.zeros((n, 2))
for i, name in enumerate(node_names):
    g = node_group[name]
    seat_angle = 2 * np.pi * group_counts[g] / group_sizes[g] + 2.5
    group_counts[g] += 1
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

positions = (positions - positions.min(axis=0)) / (positions.max(axis=0) - positions.min(axis=0) + 1e-6)

# Square canvas (2400x2400 final): data units equal output px at 600x600 before scale=4
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 30, 20, 70, 30
PLOT_W_PX = 600 - MARGIN_L - MARGIN_R
PLOT_H_PX = 600 - MARGIN_T - MARGIN_B
positions[:, 0] *= PLOT_W_PX
positions[:, 1] *= PLOT_H_PX

# Marker size encodes degree; the pixel declutter below keeps circles from touching
marker_sizes = 34 + degree * 8
marker_r_px = marker_sizes / 2
footprint_px = marker_r_px + 10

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
    # Clamp, never rescale, so marker radii stay valid
    for i in range(n):
        positions[i, 0] = np.clip(positions[i, 0], footprint_px[i], PLOT_W_PX - footprint_px[i])
        positions[i, 1] = np.clip(positions[i, 1], footprint_px[i], PLOT_H_PX - footprint_px[i])
    if not moved:
        break

# Recenter vertically (translation keeps the resolved spacing)
top_extent = (positions[:, 1] + marker_r_px).max()
bottom_extent = (positions[:, 1] - marker_r_px).min()
positions[:, 1] += (PLOT_H_PX - top_extent - bottom_extent) / 2

# Edge trace: one None-separated line trace
edge_x, edge_y = [], []
for src, tgt in edges:
    edge_x.extend([positions[src, 0], positions[tgt, 0], None])
    edge_y.extend([positions[src, 1], positions[tgt, 1], None])

edge_color = "rgba(80,80,80,0.30)" if THEME == "light" else "rgba(200,200,200,0.25)"
edge_trace = go.Scatter(
    x=edge_x, y=edge_y, mode="lines", line={"width": 2, "color": edge_color}, hoverinfo="none", showlegend=False
)

# Node traces: one per group so the legend shows the layers
node_traces = []
for group_id, group in enumerate(groups):
    color = IMPRINT_PALETTE[group_id % len(IMPRINT_PALETTE)]
    members = [i for i, name in enumerate(node_names) if node_group[name] == group]
    neighbours = {i: [] for i in members}
    for src, tgt in edges:
        if src in neighbours:
            neighbours[src].append(node_names[tgt])
        if tgt in neighbours:
            neighbours[tgt].append(node_names[src])
    node_traces.append(
        go.Scatter(
            x=positions[members, 0],
            y=positions[members, 1],
            mode="markers+text",
            marker={
                "size": marker_sizes[members],
                "color": color,
                "opacity": 1,
                "line": {"width": 2, "color": PAGE_BG},
            },
            text=[node_names[i] for i in members],
            textposition="middle center",
            textfont={"size": 13, "color": label_ink(color), "family": "Arial, Helvetica, sans-serif"},
            customdata=[[node_names[i], degree[i], ", ".join(map(str, neighbours[i]))] for i in members],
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

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
