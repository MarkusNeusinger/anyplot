""" anyplot.ai
hive-basic: Basic Hive Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Apply seaborn theme with theme-adaptive colors
sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
SOURCE = "Source module"  # role: source
TARGET = "Target module"  # role: target
SOURCE_GROUP = "Source module type"  # role: source_group
TARGET_GROUP = "Target module type"  # role: target_group
NODE = "Module"  # role: extra
GROUP = "Module type"  # role: extra
DEGREE = "Degree (connections)"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# df has one row per edge with the module type of both ends.
module_type = {f"M{i}": ["core", "utility", "interface"][i // 10] for i in range(30)}
df = pd.DataFrame(
    [
        # Core to utility connections
        ("M0", "M10"),
        ("M0", "M11"),
        ("M1", "M12"),
        ("M2", "M13"),
        ("M3", "M14"),
        ("M4", "M15"),
        ("M5", "M16"),
        ("M6", "M17"),
        ("M7", "M18"),
        ("M8", "M19"),
        # Utility to interface connections
        ("M10", "M20"),
        ("M11", "M21"),
        ("M12", "M22"),
        ("M13", "M23"),
        ("M14", "M24"),
        ("M15", "M25"),
        ("M16", "M26"),
        ("M17", "M27"),
        ("M18", "M28"),
        ("M19", "M29"),
        # Core to interface connections (direct)
        ("M0", "M20"),
        ("M1", "M23"),
        ("M3", "M25"),
        ("M5", "M27"),
        ("M9", "M29"),
        # Further connections between two types
        ("M7", "M10"),
        ("M9", "M20"),
        ("M10", "M28"),
        ("M18", "M20"),
    ],
    columns=[SOURCE, TARGET],
)
df[SOURCE_GROUP] = df[SOURCE].map(module_type)
df[TARGET_GROUP] = df[TARGET].map(module_type)

# Plot: reads only df and the constants above
# One row per module: its axis group comes from the edge ends
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis([NODE, GROUP], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis([NODE, GROUP], axis=1),
    ]
)
nodes = ends.drop_duplicates(NODE).reset_index(drop=True)
groups = list(dict.fromkeys(nodes[GROUP]))
n_groups = len(groups)
axis_angles = {g: np.pi / 2 + 2 * np.pi * i / n_groups for i, g in enumerate(groups)}
axis_colors = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}

# Position along each axis: rank of the degree (edges per node, counted from df) within its group
nodes = nodes.copy()
edge_ends = pd.concat([df[SOURCE], df[TARGET]])
nodes[DEGREE] = nodes[NODE].map(edge_ends.value_counts()).fillna(0).astype(int)
# Ties in degree are ordered by first appearance, so every node keeps its own spot on the axis
rank = nodes.groupby(GROUP)[DEGREE].rank(method="first") - 1
group_size = nodes.groupby(GROUP)[DEGREE].transform("size")
nodes["radius"] = (0.2 + 0.8 * rank / (group_size - 1).replace(0, np.nan)).fillna(0.6)
nodes["angle"] = nodes[GROUP].map(axis_angles)
nodes["x"] = nodes["radius"] * np.cos(nodes["angle"])
nodes["y"] = nodes["radius"] * np.sin(nodes["angle"])

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Radial axes with group labels
for group, angle in axis_angles.items():
    ax.plot([0, 1.1 * np.cos(angle)], [0, 1.1 * np.sin(angle)], color=INK_SOFT, linewidth=1.2, alpha=0.3, zorder=1)
    ax.text(
        1.25 * np.cos(angle),
        1.25 * np.sin(angle),
        group.upper(),
        fontsize=12,
        fontweight="bold",
        ha="center",
        va="center",
        color=axis_colors[group],
    )

# Edges as cubic Bezier curves that leave each axis at 60 degrees
EDGE_ANGLE = np.radians(60)  # angle between an edge and the axis where it starts
EDGE_REACH = 0.1  # length of each end's handle, as a share of the edge's chord
node_pos = nodes.set_index(NODE)[["x", "y"]]
t = np.linspace(0, 1, 80)
curves = []
for edge_id, (source, target) in enumerate(zip(df[SOURCE], df[TARGET], strict=True)):
    src_x, src_y = node_pos.loc[source]
    tgt_x, tgt_y = node_pos.loc[target]
    src, tgt = np.array([src_x, src_y]), np.array([tgt_x, tgt_y])
    # Each end leaves its axis at EDGE_ANGLE: radial part toward the other end's radius, tangential part toward its axis
    ctrl = []
    for here, there in ((src, tgt), (tgt, src)):
        radial = here / np.linalg.norm(here)
        side = np.sign(radial[0] * there[1] - radial[1] * there[0]) or 1.0
        tangent = side * np.array([-radial[1], radial[0]])
        toward = 1.0 if np.linalg.norm(there) > np.linalg.norm(here) else -1.0
        direction = toward * np.cos(EDGE_ANGLE) * radial + np.sin(EDGE_ANGLE) * tangent
        ctrl.append(here + EDGE_REACH * np.linalg.norm(tgt - src) * direction)
    curve = (
        np.outer((1 - t) ** 3, src)
        + np.outer(3 * (1 - t) ** 2 * t, ctrl[0])
        + np.outer(3 * (1 - t) * t**2, ctrl[1])
        + np.outer(t**3, tgt)
    )
    curves.append(pd.DataFrame({"edge_id": edge_id, "x": curve[:, 0], "y": curve[:, 1]}))
edge_curves = pd.concat(curves, ignore_index=True)

sns.lineplot(
    data=edge_curves,
    x="x",
    y="y",
    units="edge_id",
    estimator=None,
    sort=False,
    color=INK_SOFT,
    alpha=0.55,
    linewidth=1.0,
    legend=False,
    ax=ax,
    zorder=2,
)

# Nodes on their group's axis
sns.scatterplot(
    data=nodes,
    x="x",
    y="y",
    hue=GROUP,
    hue_order=groups,
    palette=[axis_colors[g] for g in groups],
    s=130,
    alpha=0.9,
    edgecolor=PAGE_BG,
    linewidth=1,
    ax=ax,
    legend=False,
    zorder=3,
)

# Legend names the groups; its title names the position encoding
legend_handles = [
    Line2D(
        [],
        [],
        linestyle="none",
        marker="o",
        markersize=130**0.5,
        markerfacecolor=axis_colors[g],
        markeredgecolor=PAGE_BG,
        markeredgewidth=1,
        alpha=0.9,
        label=f"{g.title()} Modules",
    )
    for g in groups
]
fig.legend(
    handles=legend_handles,
    title=f"Distance from center = rank by {DEGREE.lower()}",
    loc="lower center",
    bbox_to_anchor=(0.5, 0.02),
    fontsize=8,
    title_fontsize=8,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)

# Style
ax.set_xlim(-1.45, 1.45)
ax.set_ylim(-1.45, 1.45)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("hive-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="bold", color=INK)
fig.subplots_adjust(left=0.02, right=0.98, bottom=0.14, top=0.93)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
