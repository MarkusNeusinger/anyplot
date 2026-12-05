"""anyplot.ai
network-hierarchical: Hierarchical Network Graph with Tree Layout
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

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
    },
)

# Columns: set these to your table's column names
NODE = "Name"  # role: node
PARENT = "Parent"  # role: parent
LEVEL = "Depth level"  # role: level
KIND = "Entry type"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("tree.csv")
# One row per node; the parent column holds the parent's name (missing for the root).
df = pd.DataFrame(
    [
        ("project/", None, 0, "directory"),
        ("src/", "project/", 1, "directory"),
        ("config/", "project/", 1, "directory"),
        ("tests/", "project/", 1, "directory"),
        ("docs/", "project/", 1, "directory"),
        ("build/", "project/", 1, "directory"),
        ("components/", "src/", 2, "directory"),
        ("utils/", "src/", 2, "directory"),
        ("models/", "src/", 2, "directory"),
        ("settings.yaml", "config/", 2, "file"),
        ("env.json", "config/", 2, "file"),
        ("unit/", "tests/", 2, "directory"),
        ("integration/", "tests/", 2, "directory"),
        ("api/", "docs/", 2, "directory"),
        ("guide.md", "docs/", 2, "file"),
        ("button.py", "components/", 3, "file"),
        ("input.py", "components/", 3, "file"),
        ("form.py", "components/", 3, "file"),
        ("helpers.py", "utils/", 3, "file"),
        ("validators.py", "utils/", 3, "file"),
        ("user.py", "models/", 3, "file"),
        ("data.py", "models/", 3, "file"),
    ],
    columns=[NODE, PARENT, LEVEL, KIND],
)

# Plot: reads only df and the constants above
# Layout: root at the left, one column per level; leaves take consecutive rows in tree order
# and every parent sits at the mean row of its children, so siblings stay grouped.
df = df.sort_values(LEVEL, kind="stable").reset_index(drop=True)
paths = {}
for name, parent in zip(df[NODE], df[PARENT], strict=True):
    paths[name] = paths.get(parent, "") + "/" + name
df["path"] = df[NODE].map(paths)
df = df.sort_values("path", kind="stable").reset_index(drop=True)

is_leaf = ~df[NODE].isin(df[PARENT])
df["y"] = np.nan
df.loc[is_leaf, "y"] = -np.arange(is_leaf.sum(), dtype=float)
for level in sorted(df[LEVEL].unique(), reverse=True)[1:]:
    mean_child_y = df[df[LEVEL] == level + 1].groupby(PARENT)["y"].mean()
    at_level = df[LEVEL] == level
    df.loc[at_level & ~is_leaf, "y"] = df.loc[at_level & ~is_leaf, NODE].map(mean_child_y).astype(float)
df["x"] = df[LEVEL].astype(float)

kind_colors = {kind: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, kind in enumerate(df[KIND].unique())}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Edges first (underneath nodes): each node connects to its parent
coords = df.set_index(NODE)[["x", "y"]]
for name, parent in zip(df[NODE], df[PARENT], strict=True):
    if parent not in coords.index:
        continue
    x0, y0 = coords.loc[parent]
    x1, y1 = coords.loc[name]
    ax.plot([x0, x1], [y0, y1], color=INK_SOFT, linewidth=1.0, alpha=0.4, zorder=1)

# Nodes: color by entry type; seaborn's own hue legend explains the colors
sns.scatterplot(
    data=df,
    x="x",
    y="y",
    hue=KIND,
    palette=kind_colors,
    s=200,
    edgecolor=INK_SOFT,
    linewidth=1.0,
    alpha=0.9,
    zorder=2,
    ax=ax,
)
sns.move_legend(ax, "lower left", title=KIND, fontsize=8, title_fontsize=8, frameon=False, labelspacing=1.0)

# Labels: leaves to the right of their node, inner nodes on the side away from the incoming edge
# (above when the parent sits lower, below when it sits higher); the root is bold
parent_y = df[PARENT].map(coords["y"])
for name, x, y, leaf, level, py in zip(df[NODE], df["x"], df["y"], is_leaf, df[LEVEL], parent_y, strict=True):
    is_root = level == df[LEVEL].min()
    below = py > y
    ax.annotate(
        name,
        (x, y),
        textcoords="offset points",
        xytext=(12, 0) if leaf else (0, -11 if below else 11),
        ha="left" if leaf else "center",
        va="center" if leaf else ("top" if below else "bottom"),
        fontsize=9 if is_root else 8,
        fontweight="bold" if is_root else "normal",
        color=INK,
    )

# Style
ax.set_title("network-hierarchical · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=10)
ax.set_xlim(df["x"].min() - 0.3, df["x"].max() + 0.9)
ax.set_ylim(df["y"].min() - 0.7, df["y"].max() + 1.0)
ax.set_axis_off()

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
