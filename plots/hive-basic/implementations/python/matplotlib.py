""" anyplot.ai
hive-basic: Basic Hive Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-05
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per axis in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source module"  # role: source
TARGET = "Target module"  # role: target
SOURCE_GROUP = "Source type"  # role: source_group
TARGET_GROUP = "Target type"  # role: target_group
WEIGHT = "Import count"  # role: weight

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
module_type = {
    **dict.fromkeys(["Engine", "Config", "Logger", "Cache", "Scheduler", "Memory", "Kernel"], "Core"),
    **dict.fromkeys(["Parser", "Validator", "Formatter", "Converter", "Helper", "Compressor", "Crypto"], "Utility"),
    **dict.fromkeys(["API", "Web", "CLI", "SDK", "Gateway", "Mobile"], "Interface"),
}
dependencies = [
    ("Engine", "Parser", 5),
    ("Engine", "Validator", 4),
    ("Config", "Parser", 3),
    ("Logger", "Formatter", 4),
    ("Cache", "Helper", 2),
    ("Scheduler", "Converter", 2),
    ("Memory", "Compressor", 3),
    ("Kernel", "Crypto", 4),
    ("Engine", "Helper", 2),
    ("Logger", "Helper", 1),
    ("Engine", "API", 5),
    ("Config", "CLI", 3),
    ("Kernel", "Gateway", 4),
    ("Memory", "SDK", 2),
    ("Web", "Logger", 2),
    ("CLI", "Scheduler", 2),
    ("Mobile", "Cache", 1),
    ("Gateway", "Engine", 3),
    ("API", "Parser", 5),
    ("API", "Validator", 4),
    ("Web", "Formatter", 3),
    ("SDK", "Converter", 2),
    ("CLI", "Helper", 3),
    ("Gateway", "Compressor", 3),
    ("Gateway", "Crypto", 4),
    ("Web", "Parser", 2),
    ("Mobile", "Formatter", 2),
    ("API", "Crypto", 3),
    ("Mobile", "Validator", 1),
]
df = pd.DataFrame(dependencies, columns=[SOURCE, TARGET, WEIGHT])
df[SOURCE_GROUP] = df[SOURCE].map(module_type)
df[TARGET_GROUP] = df[TARGET].map(module_type)

# Plot: reads only df and the constants above
groups = list(pd.unique(df[[SOURCE_GROUP, TARGET_GROUP]].to_numpy().ravel()))
n_axes = len(groups)
axis_angle = {g: np.pi / 2 + i * 2 * np.pi / n_axes for i, g in enumerate(groups)}
axis_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}
inner_radius, outer_radius = 0.12, 0.95

# Nodes: one row per distinct module, ranked on its axis by degree (ties broken by name)
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["node", "group"], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["node", "group"], axis=1),
    ]
)
nodes = (
    ends.groupby("node")
    .agg(group=("group", "first"), degree=("group", "size"))
    .reset_index()
    .sort_values(["degree", "node"])
)
nodes["rank"] = nodes.groupby("group").cumcount()
nodes["radius"] = inner_radius + (nodes["rank"] + 0.5) / nodes.groupby("group")["node"].transform("size") * (
    outer_radius - inner_radius
)
nodes["x"] = nodes["radius"] * np.cos(nodes["group"].map(axis_angle))
nodes["y"] = nodes["radius"] * np.sin(nodes["group"].map(axis_angle))
pos = nodes.set_index("node")

# Edges: quadratic curves between axes, control point on the angle between the two axes
cross = df[df[SOURCE_GROUP] != df[TARGET_GROUP]]
t = np.linspace(0, 1, 60)[:, None]
curves = []
for src, dst, src_group, dst_group in zip(
    cross[SOURCE], cross[TARGET], cross[SOURCE_GROUP], cross[TARGET_GROUP], strict=True
):
    p0 = pos.loc[src, ["x", "y"]].to_numpy(dtype=float)
    p2 = pos.loc[dst, ["x", "y"]].to_numpy(dtype=float)
    spread = (axis_angle[dst_group] - axis_angle[src_group] + np.pi) % (2 * np.pi) - np.pi
    mid_angle = axis_angle[src_group] + spread / 2
    control_radius = 0.6 * (pos.loc[src, "radius"] + pos.loc[dst, "radius"]) / 2
    p1 = control_radius * np.array([np.cos(mid_angle), np.sin(mid_angle)])
    curves.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t**2 * p2)
edge_widths = 0.6 + 0.45 * cross[WEIGHT].to_numpy(dtype=float)
edge_colors = cross[SOURCE_GROUP].map(axis_color).tolist()

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.07)

for g in groups:
    angle = axis_angle[g]
    ax.plot(
        [inner_radius * np.cos(angle), outer_radius * np.cos(angle)],
        [inner_radius * np.sin(angle), outer_radius * np.sin(angle)],
        color=axis_color[g],
        linewidth=2.5,
        solid_capstyle="round",
        zorder=1,
    )
    ax.text(
        (outer_radius + 0.1) * np.cos(angle),
        (outer_radius + 0.1) * np.sin(angle),
        g,
        fontsize=13,
        fontweight="bold",
        ha="center",
        va="center",
        color=axis_color[g],
    )

ax.add_collection(LineCollection(curves, colors=edge_colors, linewidths=edge_widths, alpha=0.5, zorder=2))

ax.scatter(nodes["x"], nodes["y"], s=70, c=nodes["group"].map(axis_color), edgecolors=PAGE_BG, linewidths=0.8, zorder=3)

# Node labels sit on the outer side of each axis, away from the edges
for name, row in nodes.set_index("node").iterrows():
    side = np.cos(axis_angle[row["group"]])
    ax.annotate(
        name,
        (row["x"], row["y"]),
        xytext=(-7 if side < -0.1 else 7, 0),
        textcoords="offset points",
        ha="right" if side < -0.1 else "left",
        va="center",
        fontsize=8.5,
        color=INK,
        path_effects=[pe.withStroke(linewidth=2.5, foreground=PAGE_BG)],
        zorder=4,
    )

ax.set_xlim(-1.2, 1.2)
ax.set_ylim(-0.95, 1.2)
ax.set_aspect("equal")
ax.axis("off")

ax.set_title("hive-basic · python · matplotlib · anyplot.ai", fontsize=13, fontweight="medium", color=INK, pad=6)
ax.text(
    0.5,
    -0.02,
    "Distance from center: node degree, lowest to highest outward · edge width: import count",
    transform=ax.transAxes,
    ha="center",
    va="top",
    fontsize=8.5,
    color=INK_SOFT,
)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
