"""anyplot.ai
scatter-connected-temporal: Connected Scatter Plot with Temporal Path
Library: seaborn 0.13.2 | Python 3.13.16
Quality: pending | Updated: 2026-10-08
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: brand green first
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (points and lines on the page): early → recent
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

# Columns: set these to your table's column names
VOLUME = "Average Daily Volume (million shares)"  # role: x
PRICE = "Closing Price (USD)"  # role: y
MONTH = "Month"  # role: time

# Data: replace this block with your own table, for example df = pd.read_csv("stock.csv")
# Monthly closing price vs. average daily trading volume for a fictional stock, Jan 2023 – Dec 2024
df = pd.DataFrame(
    {
        MONTH: pd.date_range("2023-01-01", periods=24, freq="MS"),
        VOLUME: [4.1, 4.6, 5.8, 6.4, 5.9, 7.8, 9.6, 10.4, 8.2, 6.1, 5.3, 5.9]
        + [7.1, 6.3, 5.5, 5.0, 5.4, 6.8, 8.1, 9.0, 7.4, 6.2, 5.8, 7.5],
        PRICE: [102, 108, 115, 121, 118, 109, 98, 92, 95, 104, 113, 125]
        + [134, 129, 121, 117, 124, 136, 148, 155, 149, 141, 146, 158],
    }
)

# Plot: reads only df and the constants above
n = len(df)
order = np.arange(n, dtype=float)
volume = df[VOLUME].to_numpy(dtype=float)
price = df[PRICE].to_numpy(dtype=float)
month_labels = df[MONTH].dt.strftime("%b %Y")

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0.11, bottom=0.13, right=0.88, top=0.82)

# Background: seaborn KDE contours showing where price/volume spent most of the two years
sns.kdeplot(data=df, x=VOLUME, y=PRICE, levels=3, color=INK_SOFT, alpha=0.2, linewidths=0.7, bw_adjust=1.2, ax=ax)

# Temporal path: LineCollection with the Imprint sequential gradient, in data order (never sorted)
norm = plt.Normalize(order[0], order[-1])
points = np.column_stack([volume, price])
segments = np.stack([points[:-1], points[1:]], axis=1)
lc = LineCollection(segments, cmap=imprint_seq, norm=norm, linewidths=1.8, zorder=2, alpha=0.85)
lc.set_array(order[:-1])
ax.add_collection(lc)

# Scatter markers with temporal hue encoding via seaborn continuous palette
sns.scatterplot(
    data=df,
    x=VOLUME,
    y=PRICE,
    hue=order,
    hue_norm=(order[0], order[-1]),
    palette=imprint_seq,
    s=120,
    edgecolor=PAGE_BG,
    linewidth=0.6,
    legend=False,
    zorder=3,
    ax=ax,
)

# Directional arrow on the longest segment (in axis-normalised steps) makes time direction explicit
vol_span, price_span = np.nanmax(volume) - np.nanmin(volume), np.nanmax(price) - np.nanmin(price)
steps = np.hypot(np.diff(volume) / vol_span, np.diff(price) / price_span)
i_dir = int(np.nanargmax(steps))
ax.annotate(
    "",
    xy=(volume[i_dir + 1], price[i_dir + 1]),
    xytext=(volume[i_dir], price[i_dir]),
    arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.4, "mutation_scale": 14},
    zorder=4,
)

# Key time-point annotations: start, volume spike, end of year one, rally peak, end
peak_before_end = int(np.nanargmax(price[:-1]))
key_points = {
    0: (-8, -22),
    int(np.nanargmax(volume)): (-6, -24),
    n // 2 - 1: (-62, 30),
    peak_before_end: (6, 14),
    n - 1: (14, 8),
}
for idx, offset in key_points.items():
    ax.annotate(
        month_labels.iloc[idx],
        (volume[idx], price[idx]),
        textcoords="offset points",
        xytext=offset,
        fontsize=9,
        fontweight="bold",
        color=INK,
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 0.9, "connectionstyle": "arc3,rad=0.2"},
    )

# Narrative subtitle
ax.text(
    0.5,
    1.03,
    f"Fictional stock: how price and trading volume moved together, {month_labels.iloc[0]} – {month_labels.iloc[-1]}",
    transform=ax.transAxes,
    fontsize=8,
    color=INK_SOFT,
    ha="center",
    va="bottom",
    style="italic",
)

ax.set_xlabel(VOLUME, fontsize=10)
ax.set_ylabel(PRICE, fontsize=10)
ax.set_title(
    "scatter-connected-temporal · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=22, color=INK
)
ax.tick_params(axis="both", labelsize=8)
sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

ax.set_xlim(np.nanmin(volume) - 0.13 * vol_span, np.nanmax(volume) + 0.13 * vol_span)
ax.set_ylim(np.nanmin(price) - 0.15 * price_span, np.nanmax(price) + 0.15 * price_span)

# Colorbar for temporal scale
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, pad=0.02, aspect=30, shrink=0.85)
tick_idx = np.unique(np.linspace(0, n - 1, 5).round().astype(int))
cbar.set_ticks(tick_idx)
cbar.set_ticklabels(month_labels.iloc[tick_idx])
cbar.set_label(MONTH, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
