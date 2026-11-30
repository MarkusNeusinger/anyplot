"""anyplot.ai
arc-basic: Basic Arc Diagram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks (colored lines on the page), stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = mcolors.LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
SOURCE = "Speaker"  # role: nodes
TARGET = "Listener"  # role: edges
WEIGHT = "Connection strength"  # role: weights

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Nodes sit on the line in the order they first appear in the table.
df = pd.DataFrame(
    {
        SOURCE: [
            "Elizabeth", "Darcy", "Jane", "Jane", "Bingley", "Wickham", "Elizabeth", "Charlotte",
            "Kitty", "Elizabeth", "Elizabeth", "Darcy", "Jane", "Bingley", "Lydia", "Collins",
            "Charlotte",
        ],
        TARGET: [
            "Darcy", "Jane", "Bingley", "Wickham", "Lydia", "Collins", "Charlotte", "Kitty",
            "Mary", "Bingley", "Mary", "Lydia", "Lydia", "Charlotte", "Kitty",
            "Mary", "Mary",
        ],
        WEIGHT: [3, 2, 3, 1, 2, 1, 1, 1, 2, 2, 1, 2, 2, 2, 1, 2, 1],
    }
)  # fmt: skip

# Plot: reads only df and the constants above
nodes = list(dict.fromkeys(df[[SOURCE, TARGET]].to_numpy().ravel()))
index = {name: i for i, name in enumerate(nodes)}
n_nodes = len(nodes)
norm = mcolors.Normalize(vmin=df[WEIGHT].min(), vmax=df[WEIGHT].max())

x_positions = np.linspace(0.06, 0.90, n_nodes)
y_baseline = 0.08
peak_per_step = 0.065  # arc height per step of node distance
max_distance = (df[TARGET].map(index) - df[SOURCE].map(index)).abs().max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Arcs via PathPatch with cubic Bezier curves, heavier arcs drawn on top
by_weight = df.sort_values(WEIGHT)
for source, target, weight in zip(by_weight[SOURCE], by_weight[TARGET], by_weight[WEIGHT], strict=True):
    start, end = index[source], index[target]
    peak = peak_per_step * abs(end - start) * 1.35
    path = mpath.Path(
        [
            (x_positions[start], y_baseline),
            (x_positions[start], y_baseline + peak),
            (x_positions[end], y_baseline + peak),
            (x_positions[end], y_baseline),
        ],
        [mpath.Path.MOVETO, mpath.Path.CURVE4, mpath.Path.CURVE4, mpath.Path.CURVE4],
    )
    ax.add_patch(
        mpatches.PathPatch(
            path,
            facecolor="none",
            edgecolor=(*imprint_seq(norm(weight))[:3], 1.0 - 0.2 * norm(weight)),
            linewidth=0.8 + weight * 1.0,
            capstyle="round",
        )
    )

ax.scatter(
    x_positions, np.full(n_nodes, y_baseline), s=200, color=INK_MUTED, edgecolors=INK_SOFT, linewidths=1.5, zorder=5
)

for x, name in zip(x_positions, nodes, strict=True):
    ax.text(x, y_baseline - 0.04, name, ha="center", va="top", fontsize=8, fontweight="bold", color=INK_SOFT)

# Colorbar for connection strength
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, shrink=0.4, aspect=15, pad=0.02)
cbar.set_label(WEIGHT, fontsize=8, color=INK)
cbar.set_ticks(np.unique(df[WEIGHT]))
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Subtle baseline spanning the node range
ax.plot(
    [x_positions[0] - 0.02, x_positions[-1] + 0.02],
    [y_baseline, y_baseline],
    color=INK,
    linewidth=0.8,
    alpha=0.15,
    zorder=1,
)

ax.set_xlim(-0.02, 0.98)
ax.set_ylim(-0.06, y_baseline + 0.75 * peak_per_step * 1.35 * max_distance + 0.02)
ax.axis("off")

ax.set_title("arc-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=20)

plt.tight_layout(pad=1.0)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
