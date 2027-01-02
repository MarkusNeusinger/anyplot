"""anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.interpolate import make_interp_spline


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
MONTH = "Month (2023–2024)"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming hours"  # role: value

# Data: replace this block with your own long table, for example df = pd.read_csv("streams.csv")
np.random.seed(42)
sample_months = pd.date_range("2023-01", periods=24, freq="ME")
rows = []
for i, genre in enumerate(["Pop", "Rock", "Hip-Hop", "Electronic", "Classical", "Jazz"]):
    base = [40, 35, 50, 30, 15, 12][i]
    trend = np.linspace(0, [10, -5, 15, 8, 2, 5][i], 24)
    seasonal = 5 * np.sin(np.linspace(0, 4 * np.pi, 24) + i)
    noise = np.random.randn(24) * 3
    hours = np.maximum(base + trend + seasonal + noise, 5)
    rows.append(pd.DataFrame({MONTH: sample_months, GENRE: genre, HOURS: hours}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
table = df.pivot_table(index=MONTH, columns=GENRE, values=HOURS, sort=False)
genres = list(table.columns)
# A missing month is bridged from its neighbours so the stream stays continuous
values = table.interpolate(limit_direction="both").to_numpy()

# Smooth spline of every layer's thickness, on a fine grid that passes through each month
x_numeric = np.arange(len(table), dtype=float)
x_smooth = np.linspace(0, len(table) - 1, 400)
degree = min(3, len(table) - 1)
thickness = np.column_stack(
    [make_interp_spline(x_numeric, values[:, i], k=degree)(x_smooth) for i in range(len(genres))]
)
thickness = np.maximum(thickness, 0)

# Silhouette centering: an invisible spacer layer below the stack pushes every slice to the middle
SPACER = " "
spacer = (thickness.sum(axis=1).max() - thickness.sum(axis=1)) / 2
smooth = pd.DataFrame(
    {
        "x": np.tile(x_smooth, len(genres) + 1),
        GENRE: np.repeat([SPACER, *genres], len(x_smooth)),
        HOURS: np.concatenate([spacer, *thickness.T]),
    }
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.histplot(
    data=smooth,
    x="x",
    weights=HOURS,
    hue=GENRE,
    hue_order=[*genres[::-1], SPACER],
    palette={SPACER: PAGE_BG, **dict(zip(genres, IMPRINT_PALETTE, strict=False))},
    multiple="stack",
    element="poly",
    bins=len(x_smooth),
    binrange=(x_smooth[0], x_smooth[-1]),
    alpha=1,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    ax=ax,
)

# Style
tick_positions = list(range(0, len(table), 4)) + [len(table) - 1]
ax.set_xticks(tick_positions)
ax.set_xticklabels([table.index[i].strftime("%b '%y") for i in tick_positions], fontsize=8, color=INK_SOFT)

ax.set_xlim(0, len(table) - 1)
peak_total = thickness.sum(axis=1).max()
ax.set_ylim(-0.04 * peak_total, 1.04 * peak_total)
ax.set_yticks([])
ax.set_ylabel(f"{HOURS} (layer thickness)", fontsize=10, color=INK, labelpad=6)
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_title("streamgraph-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

handles = ax.get_legend().legend_handles
ax.legend(
    handles=handles[:-1],
    labels=genres[::-1],
    loc="center left",
    bbox_to_anchor=(1.01, 0.5),
    fontsize=8,
    title=GENRE,
    title_fontsize=8,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    framealpha=0.9,
)

sns.despine(ax=ax, left=True, bottom=False)
ax.spines["bottom"].set_color(INK_SOFT)

fig.subplots_adjust(left=0.06, right=0.85, top=0.90, bottom=0.14)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
