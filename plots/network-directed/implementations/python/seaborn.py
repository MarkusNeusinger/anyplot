"""anyplot.ai
network-directed: Directed Network Graph
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_DARK, INK_LIGHT = "#1A1A17", "#FAF8F1"  # node label inks, chosen per fill

# Imprint palette: all eight positions, one per node group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
WEIGHT = "Import weight"  # role: weight
SOURCE_GROUP = "Source type"  # role: source_group
TARGET_GROUP = "Target type"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Software module dependencies: one row per import, with the module type of both ends
module_type = {
    "app": "core",
    "config": "core",
    "api": "services",
    "auth": "services",
    "router": "services",
    "mware": "services",
    "db": "data",
    "cache": "data",
    "model": "data",
    "log": "utils",
    "valid": "utils",
}
imports = [
    ("app", "config", 3),
    ("app", "db", 5),
    ("app", "api", 5),
    ("app", "auth", 4),
    ("api", "valid", 4),
    ("api", "router", 3),
    ("api", "log", 2),
    ("auth", "cache", 4),
    ("auth", "db", 3),
    ("auth", "log", 2),
    ("db", "config", 3),
    ("db", "log", 1),
    ("cache", "config", 2),
    ("router", "valid", 3),
    ("router", "mware", 2),
    ("model", "db", 4),
    ("model", "valid", 3),
    ("mware", "auth", 3),
    ("mware", "log", 1),
]
df = pd.DataFrame(imports, columns=[SOURCE, TARGET, WEIGHT])
df[SOURCE_GROUP] = df[SOURCE].map(module_type)
df[TARGET_GROUP] = df[TARGET].map(module_type)

# Plot: nodes and a circular layout derived from df
node_group = {
    **dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)),
}
groups = sorted(set(node_group.values()))
group_colors = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}

# Circular layout: nodes of one module type sit next to each other, so no edge passes under a node
nodes = pd.DataFrame({"module": list(node_group), "group": list(node_group.values())}).sort_values(["group", "module"])
angle = 2 * np.pi * np.arange(len(nodes)) / len(nodes) + np.pi / 2
nodes["x"] = np.cos(angle)
nodes["y"] = np.sin(angle)
pos = nodes.set_index("module")[["x", "y"]]

NODE_AREA = 2200  # marker area in points^2
node_radius_pt = np.sqrt(NODE_AREA) / 2  # a circular marker of area s has this radius
w_min, w_max = df[WEIGHT].min(), df[WEIGHT].max()

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Edges: filled arrowheads stop at the border of the target node
for source, target, weight in df[[SOURCE, TARGET, WEIGHT]].itertuples(index=False):
    arrow = FancyArrowPatch(
        tuple(pos.loc[source]),
        tuple(pos.loc[target]),
        connectionstyle="arc3,rad=0.1",
        arrowstyle="-|>",
        mutation_scale=9,
        shrinkA=node_radius_pt + 1,
        shrinkB=node_radius_pt + 2,
        color=INK_SOFT,
        alpha=0.7,
        linewidth=0.7 + 0.35 * weight,
        zorder=1,
    )
    ax.add_patch(arrow)

# Nodes
sns.scatterplot(
    data=nodes,
    x="x",
    y="y",
    hue="group",
    palette=group_colors,
    s=NODE_AREA,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    legend=False,
    ax=ax,
    zorder=2,
)

for module, group, x, y in nodes[["module", "group", "x", "y"]].itertuples(index=False):
    r, g, b = to_rgb(group_colors[group])
    label_ink = INK_DARK if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.45 else INK_LIGHT  # contrast with the fill
    ax.text(x, y, module, ha="center", va="center", fontsize=8, fontweight="bold", color=label_ink, zorder=3)

# Legend: node groups, then the weakest and strongest edge
legend_handles = [
    Line2D(
        [0],
        [0],
        marker="o",
        linestyle="",
        markersize=8,
        markerfacecolor=group_colors[g],
        markeredgecolor=PAGE_BG,
        label=g.capitalize(),
    )
    for g in groups
]
legend_handles += [
    Line2D([0], [0], color=INK_SOFT, alpha=0.7, linewidth=0.7 + 0.35 * w, label=f"{WEIGHT} {w}") for w in (w_min, w_max)
]
ax.legend(
    handles=legend_handles,
    loc="lower center",
    ncol=3,
    fontsize=8,
    title=f"Module type / {WEIGHT.lower()}",
    title_fontsize=9,
    framealpha=0.95,
    borderpad=0.8,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK,
)

# Style
ax.set_title("network-directed · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlim(-1.25, 1.25)
ax.set_ylim(-1.75, 1.2)
ax.set_aspect("equal")
ax.axis("off")

fig.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.93)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
