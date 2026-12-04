"""anyplot.ai
network-hierarchical: Hierarchical Network Graph with Tree Layout
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Imprint palette: all eight positions, one per node type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Apply seaborn theme
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
NODE = "Name"  # role: node
PARENT = "Parent"  # role: parent
LEVEL = "Depth level"  # role: level
KIND = "Entry type"  # derived below from the trailing slash of the node name

# Data: replace this block with your own table, for example df = pd.read_csv("tree.csv")
# One row per node; the parent column holds the parent's name (missing for the root).
df = pd.DataFrame(
    [
        ("project/", None, 0),
        ("src/", "project/", 1),
        ("config/", "project/", 1),
        ("tests/", "project/", 1),
        ("docs/", "project/", 1),
        ("build/", "project/", 1),
        ("components/", "src/", 2),
        ("utils/", "src/", 2),
        ("models/", "src/", 2),
        ("settings.yaml", "config/", 2),
        ("env.json", "config/", 2),
        ("unit/", "tests/", 2),
        ("integration/", "tests/", 2),
        ("api/", "docs/", 2),
        ("guide.md", "docs/", 2),
        ("button.py", "components/", 3),
        ("input.py", "components/", 3),
        ("form.py", "components/", 3),
        ("helpers.py", "utils/", 3),
        ("validators.py", "utils/", 3),
        ("user.py", "models/", 3),
        ("data.py", "models/", 3),
    ],
    columns=[NODE, PARENT, LEVEL],
)

# Plot: reads only df and the constants above
# Layout: root at the left, one column per level; leaves take consecutive rows in tree order,
# every parent sits at the mean row of its children so each subtree stays together
X_PER_LEVEL = 3.0
paths = {}
for name, parent in zip(df[NODE], df[PARENT], strict=True):
    paths[name] = (*paths.get(parent, ()), len(paths)) if pd.notna(parent) else (0,)
parent_names = set(df[PARENT].dropna())
leaves = sorted((n for n in df[NODE] if n not in parent_names), key=paths.get)
rows = {name: float(-i) for i, name in enumerate(leaves)}
for level in sorted(df[LEVEL].unique(), reverse=True):
    for name in df.loc[df[LEVEL] == level, PARENT].dropna().unique():
        children = df.loc[df[PARENT] == name, NODE]
        rows[name] = float(np.mean([rows[c] for c in children]))
df["x"] = df[LEVEL] * X_PER_LEVEL
df["y"] = df[NODE].map(rows)
df["is_leaf"] = ~df[NODE].isin(parent_names)

# Node size shrinks with depth
df["size"] = np.interp(df[LEVEL], [df[LEVEL].min(), df[LEVEL].max()], [330, 150])


df[KIND] = np.where(df[NODE].str.endswith("/"), "directory", "file")
kind_colors = dict(zip(["directory", "file"], IMPRINT_PALETTE, strict=False))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Edges first (underneath nodes): each node connects to its parent
coords = df.set_index(NODE)[["x", "y"]]
for name, parent in zip(df[NODE], df[PARENT], strict=True):
    if pd.isna(parent):
        continue
    x0, y0 = coords.loc[parent]
    x1, y1 = coords.loc[name]
    ax.plot([x0, x1], [y0, y1], color=INK_SOFT, linewidth=1.0, alpha=0.45, zorder=1)

# Nodes: color by entry type, size by depth
sns.scatterplot(
    data=df,
    x="x",
    y="y",
    hue=KIND,
    palette=kind_colors,
    s=df["size"].to_numpy(),
    edgecolor=INK_SOFT,
    linewidth=1.0,
    alpha=0.9,
    legend=False,
    zorder=2,
    ax=ax,
)

# Labels: leaves to the right of their node, parents above it; the root is larger and bold
for name, x, y, level, is_leaf in zip(df[NODE], df["x"], df["y"], df[LEVEL], df["is_leaf"], strict=True):
    is_root = level == df[LEVEL].min()
    ax.annotate(
        name,
        (x, y),
        textcoords="offset points",
        xytext=(9, 0) if is_leaf else (0, 9),
        ha="left" if is_leaf else "center",
        va="center" if is_leaf else "bottom",
        fontsize=10 if is_root else 8.5,
        fontweight="bold" if is_root else "normal",
        color=INK,
    )

# Style: a tree needs no axes, ticks or grid
ax.set_title("network-hierarchical · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=10)
ax.set_xlabel("")
ax.set_ylabel("")
ax.set_xticks([])
ax.set_yticks([])
ax.set_xlim(df["x"].min() - 0.6, df["x"].max() + 2.6)
ax.set_ylim(df["y"].min() - 0.8, df["y"].max() + 1.2)
ax.grid(False)
sns.despine(ax=ax, left=True, bottom=True)

handles = [
    Line2D(
        [],
        [],
        marker="o",
        linestyle="",
        markersize=9,
        markerfacecolor=color,
        markeredgecolor=INK_SOFT,
        alpha=0.9,
        label=kind,
    )
    for kind, color in kind_colors.items()
]
legend = ax.legend(
    handles=handles, title=KIND, loc="lower left", fontsize=8, title_fontsize=8.5, frameon=True, labelcolor=INK
)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_title().set_color(INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
