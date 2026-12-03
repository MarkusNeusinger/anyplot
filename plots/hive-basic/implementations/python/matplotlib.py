"""anyplot.ai
hive-basic: Basic Hive Plot
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-07
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per axis group, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
INNER_RADIUS = 0.15  # where each axis starts, as a share of the plot radius
OUTER_RADIUS = 0.85  # where each axis ends

# Columns: set these to your table's column names
SOURCE = "Source module"  # role: edges
TARGET = "Target module"  # role: extra
WEIGHT = "Call count"  # role: extra
MODULE = "Module"  # role: nodes
GROUP = "Module type"  # role: axis_attribute
IMPORTANCE = "Importance"  # role: extra

# Data: replace this block with your own tables, for example df = pd.read_csv("edges.csv")
nodes = pd.DataFrame(
    {
        MODULE: [
            "Engine",
            "Config",
            "Logger",
            "Cache",
            "Parser",
            "Validator",
            "Formatter",
            "Converter",
            "Helper",
            "API",
            "Web",
            "CLI",
            "SDK",
        ],
        GROUP: ["Core"] * 4 + ["Utility"] * 5 + ["Interface"] * 4,
        IMPORTANCE: [0.9, 0.7, 0.5, 0.3, 0.85, 0.65, 0.45, 0.25, 0.15, 0.95, 0.75, 0.55, 0.35],
    }
)
df = pd.DataFrame(
    {
        SOURCE: ["Engine", "Engine", "Config", "Logger", "Cache", "Parser", "Validator"]
        + ["Formatter", "Converter", "Helper", "Engine", "Config", "Logger"],
        TARGET: ["Parser", "Validator", "Parser", "Formatter", "Helper", "API", "API"]
        + ["Web", "SDK", "CLI", "API", "CLI", "Web"],
        WEIGHT: [120, 60, 85, 30, 20, 95, 70, 35, 25, 15, 150, 40, 18],
    }
)

# Plot: reads only df, nodes and the constants above
groups = list(nodes[GROUP].unique())
axis_angles = {g: np.pi / 2 + i * 2 * np.pi / len(groups) for i, g in enumerate(groups)}
colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}

nodes["radius"] = INNER_RADIUS + nodes[IMPORTANCE] / nodes[IMPORTANCE].max() * (OUTER_RADIUS - INNER_RADIUS)
nodes["angle"] = nodes[GROUP].map(axis_angles)
nodes["x"] = nodes["radius"] * np.cos(nodes["angle"])
nodes["y"] = nodes["radius"] * np.sin(nodes["angle"])
pos = nodes.set_index(MODULE)[["x", "y"]]
group_of = nodes.set_index(MODULE)[GROUP]

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Radial axes with their group labels
for g in groups:
    a = axis_angles[g]
    ax.plot(
        [INNER_RADIUS * np.cos(a), OUTER_RADIUS * np.cos(a)],
        [INNER_RADIUS * np.sin(a), OUTER_RADIUS * np.sin(a)],
        color=colors[g],
        linewidth=3,
        solid_capstyle="round",
        zorder=1,
    )
    ax.text(
        (OUTER_RADIUS + 0.1) * np.cos(a),
        (OUTER_RADIUS + 0.1) * np.sin(a),
        g,
        fontsize=12,
        fontweight="bold",
        ha="center",
        va="center",
        color=colors[g],
    )

# Edges: quadratic Bezier curves pulled through the center, colored by the source axis
t = np.linspace(0, 1, 50)[:, None]
curves, curve_colors = [], []
for source, target in zip(df[SOURCE], df[TARGET], strict=True):
    p0, p2 = pos.loc[source].to_numpy(), pos.loc[target].to_numpy()
    points = (1 - t) ** 2 * p0 + t**2 * p2
    curves.append(np.stack([points[:-1], points[1:]], axis=1))
    curve_colors.append(colors[group_of[source]])
widths = 0.6 + 2.2 * df[WEIGHT] / df[WEIGHT].max()
lc = LineCollection(
    np.concatenate(curves),
    colors=np.repeat(curve_colors, len(t) - 1),
    linewidths=np.repeat(widths, len(t) - 1),
    alpha=0.45,
    zorder=2,
)
ax.add_collection(lc)

# Nodes and their labels
ax.scatter(nodes["x"], nodes["y"], s=110, c=nodes[GROUP].map(colors), edgecolors=PAGE_BG, linewidths=1, zorder=3)
for _, node in nodes.iterrows():
    left = np.cos(node["angle"]) >= -0.1
    ax.text(
        node["x"] + (0.04 if left else -0.05),
        node["y"] + (0.0 if left else 0.035),
        node[MODULE],
        fontsize=9,
        ha="left" if left else "right",
        va="center",
        color=INK,
    )
ax.scatter(0, 0, s=60, c=PAGE_BG, edgecolors=INK_SOFT, linewidths=1, zorder=4)

# Style
ax.set_xlim(-1.12, 1.12)
ax.set_ylim(-1.0, 1.12)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("hive-basic · python · matplotlib · anyplot.ai", fontsize=14, fontweight="medium", color=INK, pad=10)

handles = [
    Line2D(
        [0], [0], marker="o", color="none", markerfacecolor=colors[g], markersize=8, markeredgecolor=PAGE_BG, label=g
    )
    for g in groups
]
leg = ax.legend(
    handles=handles, title=GROUP, loc="lower center", fontsize=9, title_fontsize=9, frameon=True, ncol=len(groups)
)
leg.get_frame().set_facecolor(PAGE_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)
ax.text(
    0,
    -0.66,
    f"Distance from center = {IMPORTANCE.lower()}  ·  curve width = {WEIGHT.lower()}",
    fontsize=9,
    ha="center",
    va="center",
    color=INK_SOFT,
)

fig.subplots_adjust(left=0.02, right=0.98, top=0.94, bottom=0.02)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
