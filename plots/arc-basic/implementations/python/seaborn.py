""" anyplot.ai
arc-basic: Basic Arc Diagram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (arcs are lines on the page), stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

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
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
ARC_HEIGHT_PER_STEP = 0.4  # arc height per node of distance
ARC_POINTS = 80  # points per drawn arc

# Columns: set these to your table's column names
EDGE_ENDS = ["Gene A", "Gene B"]  # role: edges
WEIGHT = "Interaction confidence (1-5)"  # role: weights

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv").
# Nodes are placed along the line in order of first appearance, so list the chain of neighbours first.
df = pd.DataFrame(
    {
        EDGE_ENDS[0]: [
            "GATA1", "KLF1", "TAL1", "LMO2", "RUNX1", "CEBPA", "SPI1", "MYB",
            "FLI1", "ETV6", "IKZF1",
            "GATA1", "GATA1", "KLF1", "TAL1", "LMO2", "RUNX1", "CEBPA",
            "SPI1", "MYB", "FLI1", "TAL1",
        ],
        EDGE_ENDS[1]: [
            "KLF1", "TAL1", "LMO2", "RUNX1", "CEBPA", "SPI1", "MYB", "FLI1",
            "ETV6", "IKZF1", "GFI1",
            "TAL1", "LMO2", "LMO2", "CEBPA", "SPI1", "MYB", "FLI1",
            "GFI1", "IKZF1", "GFI1", "RUNX1",
        ],
        WEIGHT: [
            4, 3, 5, 2, 3, 5, 2, 3,
            2, 4, 3,
            5, 4, 3, 2, 4, 2, 3,
            1, 2, 1, 4,
        ],
    }
)  # fmt: skip

# Plot: reads only df and the constants above
nodes = list(pd.unique(df[EDGE_ENDS].to_numpy().ravel()))
position = {name: i for i, name in enumerate(nodes)}
levels = sorted(df[WEIGHT].unique())
level_names = [str(level) for level in levels]

# Arc coordinates in long form: one semicircle per edge, height growing with distance
t = np.linspace(0, np.pi, ARC_POINTS)
arc_frames = []
for edge_id, (src, tgt, weight) in enumerate(zip(df[EDGE_ENDS[0]], df[EDGE_ENDS[1]], df[WEIGHT], strict=True)):
    x1, x2 = position[src], position[tgt]
    half = abs(x2 - x1) / 2
    arc_frames.append(
        pd.DataFrame(
            {
                "x": (x1 + x2) / 2 - half * np.cos(t),
                "y": ARC_HEIGHT_PER_STEP * 2 * half * np.sin(t),
                "level": str(weight),
                "edge_id": edge_id,
            }
        )
    )
arc_df = pd.concat(arc_frames, ignore_index=True)

ramp_positions = np.linspace(0, 1, len(levels))
palette = [imprint_seq(v) for v in ramp_positions]
widths = list(np.linspace(1.6, 4.4, len(levels)))
top = arc_df["y"].max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Arcs: colour and thickness by weight, one line per edge via units
sns.lineplot(
    data=arc_df,
    x="x",
    y="y",
    hue="level",
    hue_order=level_names,
    size="level",
    size_order=level_names,
    sizes=widths,
    palette=palette,
    units="edge_id",
    estimator=None,
    alpha=0.7,
    sort=False,
    ax=ax,
)
ax.legend(
    title=WEIGHT,
    title_fontsize=8,
    fontsize=8,
    loc="upper left",
    frameon=True,
    fancybox=False,
    framealpha=0.9,
    borderpad=1.0,
)

# Nodes on the baseline
node_df = pd.DataFrame({"x": np.arange(len(nodes)), "y": 0.0})
sns.scatterplot(
    data=node_df, x="x", y="y", s=70, color=INK_SOFT, edgecolor=PAGE_BG, linewidth=1.0, zorder=5, legend=False, ax=ax
)
for i, name in enumerate(nodes):
    ax.text(i, -top * 0.04, name, ha="center", va="top", fontsize=8, fontweight="medium", color=INK)

ax.set_xlim(-0.7, len(nodes) - 0.3)
ax.set_ylim(-top * 0.14, top * 1.08)
ax.set_title("arc-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel("")
ax.set_ylabel("")
ax.set_xticks([])
ax.set_yticks([])
sns.despine(ax=ax, left=True, bottom=True)
ax.axhline(y=0, color=INK_SOFT, linewidth=1.2, alpha=0.3, zorder=1)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
