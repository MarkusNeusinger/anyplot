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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source module"  # role: source
TARGET = "Target module"  # role: target
SOURCE_GROUP = "Source group"  # role: source_group
TARGET_GROUP = "Target group"  # role: target_group
WEIGHT = "Calls per build"  # role: weight

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
group_of = {
    **dict.fromkeys(["Engine", "Config", "Logger", "Cache", "Scheduler", "Auth", "Storage"], "Core"),
    **dict.fromkeys(["Parser", "Validator", "Formatter", "Converter", "Helper", "Crypto", "Compressor"], "Utility"),
    **dict.fromkeys(["API", "Web", "CLI", "SDK", "Admin", "Mobile", "Webhook"], "Interface"),
}
links = [
    ("Engine", "Parser", 5),
    ("Engine", "Validator", 6),
    ("Engine", "API", 1),
    ("Engine", "Helper", 6),
    ("Config", "Parser", 1),
    ("Config", "CLI", 6),
    ("Config", "Validator", 2),
    ("Logger", "Formatter", 2),
    ("Logger", "Web", 5),
    ("Logger", "Admin", 4),
    ("Cache", "Helper", 1),
    ("Cache", "Converter", 1),
    ("Scheduler", "Crypto", 2),
    ("Scheduler", "Webhook", 5),
    ("Auth", "Crypto", 6),
    ("Auth", "API", 3),
    ("Auth", "Mobile", 4),
    ("Storage", "Compressor", 2),
    ("Storage", "Converter", 1),
    ("Storage", "SDK", 1),
    ("Parser", "API", 5),
    ("Parser", "Web", 6),
    ("Validator", "API", 5),
    ("Validator", "Admin", 6),
    ("Formatter", "Web", 5),
    ("Formatter", "CLI", 6),
    ("Converter", "SDK", 5),
    ("Helper", "CLI", 2),
    ("Crypto", "Mobile", 2),
    ("Crypto", "API", 5),
    ("Compressor", "Webhook", 3),
    ("Compressor", "SDK", 6),
]
df = pd.DataFrame(links, columns=[SOURCE, TARGET, WEIGHT])
df[SOURCE_GROUP] = df[SOURCE].map(group_of)
df[TARGET_GROUP] = df[TARGET].map(group_of)

# Plot: reads only df and the constants above
groups = list(dict.fromkeys(pd.concat([df[SOURCE_GROUP], df[TARGET_GROUP]]).dropna()))
n_axes = len(groups)
axis_angle = {g: np.pi / 2 - i * 2 * np.pi / n_axes for i, g in enumerate(groups)}
axis_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}
inner_radius, outer_radius = 0.1, 0.95

# Node position along its axis: weighted degree (sum of the weights of its edges)
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP, WEIGHT]].set_axis(["node", "group", "w"], axis=1),
        df[[TARGET, TARGET_GROUP, WEIGHT]].set_axis(["node", "group", "w"], axis=1),
    ]
)
nodes = ends.groupby("node", sort=False).agg(group=("group", "first"), strength=("w", "sum"))
span = nodes["strength"].max() - nodes["strength"].min()
nodes["radius"] = inner_radius + (nodes["strength"] - nodes["strength"].min()) / span * (outer_radius - inner_radius)
nodes["angle"] = nodes["group"].map(axis_angle)
nodes["x"] = nodes["radius"] * np.cos(nodes["angle"])
nodes["y"] = nodes["radius"] * np.sin(nodes["angle"])

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.93)
ax.set_facecolor(PAGE_BG)

# Axes
for g in groups:
    a = axis_angle[g]
    ax.plot(
        [inner_radius * np.cos(a), outer_radius * np.cos(a)],
        [inner_radius * np.sin(a), outer_radius * np.sin(a)],
        color=axis_color[g],
        linewidth=3.5,
        solid_capstyle="round",
        zorder=1,
    )
    ax.text(
        outer_radius * np.cos(a) if abs(np.cos(a)) > 0.1 else 0,
        1.1 * np.sin(a) + 0.03 if np.sin(a) > 0 else outer_radius * np.sin(a) - 0.2,
        g,
        fontsize=14,
        fontweight="bold",
        ha="center",
        va="center",
        color=axis_color[g],
    )

# Edges: quadratic curves whose control point lies on the bisector between the two axes
t = np.linspace(0, 1, 60)[:, None]
segments, colors, widths = [], [], []
for _, row in df.dropna(subset=[SOURCE, TARGET, SOURCE_GROUP, TARGET_GROUP]).iterrows():
    p0 = nodes.loc[row[SOURCE], ["x", "y"]].to_numpy(float)
    p2 = nodes.loc[row[TARGET], ["x", "y"]].to_numpy(float)
    a0, a2 = axis_angle[row[SOURCE_GROUP]], axis_angle[row[TARGET_GROUP]]
    mid = a0 + (np.angle(np.exp(1j * (a2 - a0)))) / 2
    r_ctrl = 0.55 * (np.hypot(*p0) + np.hypot(*p2)) / 2
    p1 = r_ctrl * np.array([np.cos(mid), np.sin(mid)])
    curve = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t**2 * p2
    segments.append(curve)
    colors.append(axis_color[row[SOURCE_GROUP]])
    widths.append(0.6 + 0.45 * row[WEIGHT])
ax.add_collection(LineCollection(segments, colors=colors, linewidths=widths, alpha=0.45, capstyle="round", zorder=2))

# Nodes and labels: labels sit on the clockwise side of each axis, clear of the axis labels
ax.scatter(nodes["x"], nodes["y"], s=70, c=nodes["group"].map(axis_color), edgecolors=PAGE_BG, linewidths=0.8, zorder=3)
for name, node in nodes.iterrows():
    a = node["angle"]
    side = np.array([np.sin(a), -np.cos(a)])
    ax.text(
        node["x"] + 0.045 * side[0],
        node["y"] + 0.045 * side[1],
        name,
        fontsize=8,
        ha="left" if side[0] > 0.1 else "right" if side[0] < -0.1 else "center",
        va="center",
        color=INK,
    )

# Caption naming the property behind the distance from the center
ax.text(
    0,
    -0.86,
    "Distance from the center = weighted degree (sum of a module's call weights)",
    fontsize=8,
    ha="center",
    va="center",
    color=INK_SOFT,
)

# Legend: marker-only handles
legend_handles = [
    ax.scatter([], [], s=70, c=axis_color[g], edgecolors=PAGE_BG, linewidths=0.8, label=g) for g in groups
]
leg = ax.legend(
    handles=legend_handles, loc="lower center", fontsize=9, frameon=True, ncol=n_axes, bbox_to_anchor=(0.5, 0.0)
)
leg.get_frame().set_facecolor(PAGE_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Style
ax.set_xlim(-1.2, 1.2)
ax.set_ylim(-1.1, 1.2)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("hive-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
