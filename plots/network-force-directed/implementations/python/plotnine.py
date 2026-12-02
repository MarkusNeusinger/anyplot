"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_size_identity,
    theme,
    xlim,
    ylim,
)


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your edge list's column names
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra
WEIGHT = "Weight"  # role: weight
SOURCE_DEPT = "Source department"  # role: extra
TARGET_DEPT = "Target department"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("collaborations.csv")
np.random.seed(42)

# 40-person organization across 4 departments (10 each); node ids run 0..39
departments = ["Engineering", "Design", "Marketing", "Sales"]
edges: list[tuple[int, int, int]] = []

# Intra-department edges (dense clique-like pattern, repeated per department)
for s in (0, 10, 20, 30):
    edges.extend(
        [
            (s + 0, s + 1, 3),
            (s + 0, s + 2, 2),
            (s + 0, s + 3, 2),
            (s + 1, s + 2, 3),
            (s + 1, s + 4, 2),
            (s + 2, s + 3, 2),
            (s + 2, s + 5, 1),
            (s + 3, s + 4, 3),
            (s + 3, s + 6, 2),
            (s + 4, s + 5, 2),
            (s + 4, s + 7, 1),
            (s + 5, s + 6, 3),
            (s + 5, s + 8, 2),
            (s + 6, s + 7, 2),
            (s + 6, s + 9, 1),
            (s + 7, s + 8, 3),
            (s + 7, s + 9, 2),
            (s + 8, s + 9, 2),
            (s + 0, s + 9, 1),
            (s + 1, s + 8, 1),
        ]
    )

# Cross-department bridges (weaker connections)
edges.extend(
    [
        (0, 10, 1),
        (2, 12, 1),
        (5, 15, 1),  # Engineering ↔ Design
        (10, 20, 1),
        (14, 24, 1),
        (18, 28, 1),  # Design ↔ Marketing
        (20, 30, 1),
        (23, 33, 1),
        (27, 37, 1),  # Marketing ↔ Sales
        (9, 39, 1),
        (4, 34, 1),  # Engineering ↔ Sales
        (3, 23, 1),
        (7, 27, 1),  # Engineering ↔ Marketing
        (13, 33, 1),
        (16, 36, 1),  # Design ↔ Sales
    ]
)
df = pd.DataFrame(
    {
        SOURCE: [src for src, _, _ in edges],
        TARGET: [tgt for _, tgt, _ in edges],
        WEIGHT: [weight for _, _, weight in edges],
        SOURCE_DEPT: [departments[src // 10] for src, _, _ in edges],
        TARGET_DEPT: [departments[tgt // 10] for _, tgt, _ in edges],
    }
)

# Plot: reads only df and the constants above
node_ids = sorted(set(df[SOURCE]) | set(df[TARGET]))
index_of = {node: i for i, node in enumerate(node_ids)}
node_dept = {
    **dict(zip(df[SOURCE], df[SOURCE_DEPT], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_DEPT], strict=True)),
}
dept_names = list(dict.fromkeys(df[SOURCE_DEPT].tolist() + df[TARGET_DEPT].tolist()))
dept_colors = dict(zip(dept_names, IMPRINT_PALETTE, strict=False))
edge_src = df[SOURCE].map(index_of).to_numpy()
edge_tgt = df[TARGET].map(index_of).to_numpy()
edge_weight = df[WEIGHT].to_numpy()

# Fruchterman-Reingold layout with weak centering gravity to avoid empty core
n = len(node_ids)
positions = np.random.rand(n, 2) * 2 - 1
k = 0.28
gravity = 0.06
iterations = 250
temperature = 1.0

for iteration in range(iterations):
    displacement = np.zeros((n, 2))

    # Repulsive forces between all node pairs
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force

    # Attractive forces along edges, scaled by collaboration weight
    for src, tgt, weight in zip(edge_src, edge_tgt, edge_weight, strict=True):
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (weight / 3) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force

    # Weak gravity toward origin pulls clusters inward
    for i in range(n):
        displacement[i] += gravity * (-positions[i])

    # Simulated annealing cooling
    cooling = temperature * (1 - iteration / iterations)
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, cooling * 0.1)

# Normalize to [0.05, 0.95]
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.9 + 0.05

# Node degrees for size scaling
degrees = np.bincount(np.concatenate([edge_src, edge_tgt]), minlength=n)

# Department centroids — order legend spatially (left → right)
node_depts = [node_dept[node] for node in node_ids]
centroid_x = {dept: np.mean([positions[i, 0] for i in range(n) if node_depts[i] == dept]) for dept in dept_names}
legend_order = sorted(dept_names, key=lambda dept: centroid_x[dept])

node_df = pd.DataFrame(
    {
        "x": positions[:, 0],
        "y": positions[:, 1],
        "group": pd.Categorical(node_depts, categories=legend_order, ordered=True),
        "size": 3.0 + degrees * 0.4,
    }
)

# Split edges into internal (solid) vs. cross-department bridges (dashed)
is_internal = (df[SOURCE_DEPT] == df[TARGET_DEPT]).to_numpy()
edge_df = pd.DataFrame(
    {
        "x": positions[edge_src, 0],
        "y": positions[edge_src, 1],
        "xend": positions[edge_tgt, 0],
        "yend": positions[edge_tgt, 1],
        "thickness": np.where(is_internal, 0.40 + edge_weight * 0.35, 0.55 + edge_weight * 0.35),
    }
)
internal_edges = edge_df[is_internal]
bridge_edges = edge_df[~is_internal]

EDGE_COLOR = INK_SOFT
BRIDGE_COLOR = INK_MUTED

# Axis limits sit a fixed margin outside the node cloud
margin = 0.07
x_lo, x_hi = node_df["x"].min() - margin, node_df["x"].max() + margin
y_lo, y_hi = node_df["y"].min() - margin, node_df["y"].max() + margin

plot = (
    ggplot()
    # Internal edges — solid, theme-adaptive
    + geom_segment(
        data=internal_edges,
        mapping=aes(x="x", y="y", xend="xend", yend="yend", size="thickness"),
        color=EDGE_COLOR,
        alpha=0.45,
    )
    # Cross-department bridges — dashed, lighter
    + geom_segment(
        data=bridge_edges,
        mapping=aes(x="x", y="y", xend="xend", yend="yend", size="thickness"),
        color=BRIDGE_COLOR,
        alpha=0.65,
        linetype="dashed",
    )
    # Nodes on top, sized by degree
    + geom_point(data=node_df, mapping=aes(x="x", y="y", color="group", size="size"), alpha=0.95, stroke=0.5)
    + scale_color_manual(values=dept_colors, breaks=legend_order)
    + scale_size_identity()
    + guides(color=guide_legend(override_aes={"size": 3}))
    + labs(title="network-force-directed · python · plotnine · anyplot.ai", color="Department")
    + xlim(x_lo, x_hi)
    + ylim(y_lo, y_hi)
    + annotate(
        "text",
        x=(x_lo + x_hi) / 2,
        y=y_lo + 0.005,
        label=f"{n} people · {len(df)} collaborations · node size ∝ degree · dashed = cross-team",
        size=8,
        color=INK_MUTED,
        ha="center",
        va="top",
    )
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, color=INK, ha="center", margin={"b": 6}),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position=(0.02, 0.98),
        legend_direction="vertical",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
