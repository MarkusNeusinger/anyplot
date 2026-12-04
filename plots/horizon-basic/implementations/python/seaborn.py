""" anyplot.ai
horizon-basic: Horizon Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import os

import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (full list, canonical order); the horizon bands use the
# imprint_div marks ramp below instead of categorical colors
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# imprint_div on marks: matte red <- grey midpoint -> blue, with the theme's midpoint
DIV_MARKS = [(0.0, "#AE3030"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#4467A3")]
imprint_div = LinearSegmentedColormap.from_list("imprint_div", DIV_MARKS)

# Constants
N_BANDS = 3  # equal value ranges folded into each row, per polarity
BAND_ROUNDING = 5  # band height is rounded up to a multiple of this many units
X_TICK_STEP = 15  # one tick label every this many days

# Columns: set these to your table's column names
DAY = "Trading day"  # role: date
STOCK = "Sector"  # role: series
DEVIATION = "Deviation from 20-day moving average (percentage points)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("metrics.csv")
# Sector price paths (random walk plus a drift), shown as the deviation from their own
# 20-day moving average, so the series moves smoothly and drifts above and below zero.
n_days = 90
window = 20
steps = np.arange(n_days + window - 1)
drift_and_noise = {
    "TECH": (1.1 * np.cos(2 * np.pi * steps / 45) + 0.1, 1.5),
    "FINANCE": (0.0 * steps, 2.2),
    "ENERGY": (np.where(steps < 80, -0.6, 0.4), 1.4),
    "HEALTHCARE": (0.8 * np.cos(2 * np.pi * steps / 60 + 1), 1.4),
    "RETAIL": (np.where(steps < 60, -0.8, 1.0), 1.3),
}
frames = []
for i, (stock, (drift, noise_sd)) in enumerate(drift_and_noise.items()):
    rng = np.random.default_rng(42 + i)
    price = pd.Series(np.cumsum(drift + rng.normal(0, noise_sd, len(steps))))
    deviation = (price - price.rolling(window).mean()).iloc[window - 1 :]
    frames.append(pd.DataFrame({DAY: np.arange(n_days), STOCK: stock, DEVIATION: deviation.to_numpy()}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
stocks = list(df[STOCK].unique())
band_height = BAND_ROUNDING * np.ceil(df[DEVIATION].abs().max() / N_BANDS / BAND_ROUNDING)
# Band k runs from the midpoint (0.5) to a pole (0 or 1) in N_BANDS equal steps of the ramp
ramp_steps = np.arange(1, N_BANDS + 1) / N_BANDS * 0.5
gain_colors = [imprint_div(0.5 + s) for s in ramp_steps]
loss_colors = [imprint_div(0.5 - s) for s in ramp_steps]

# Theme-adaptive chrome via seaborn's rc-based theme context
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

# One row per sector via seaborn's FacetGrid, hand-filled with folded horizon bands
g = sns.FacetGrid(df, row=STOCK, row_order=stocks, sharex=True, sharey=True, despine=True)
g.fig.set_size_inches(8, 4.5)
g.fig.set_dpi(400)
g.fig.subplots_adjust(hspace=0.06, top=0.82, bottom=0.34, left=0.24, right=0.97)
g.set_titles("")

day_min, day_max = df[DAY].min(), df[DAY].max()
tick_positions = np.arange(day_min, day_max + 1, X_TICK_STEP)

for idx, (stock, ax) in enumerate(zip(stocks, g.axes.flat, strict=True)):
    rows = df[df[STOCK] == stock]
    # Resample finely so each fill ends exactly at its zero crossing, not a day short
    x = np.linspace(day_min, day_max, 20 * len(rows))
    values = np.interp(x, rows[DAY], rows[DEVIATION])

    ax.set_xlim(day_min, day_max)
    ax.set_ylim(0, band_height)
    ax.set_xticks(tick_positions)

    for band_idx in range(N_BANDS):
        band_min = band_idx * band_height
        loss_folded = np.clip(-values - band_min, 0, band_height)
        ax.fill_between(x, 0, loss_folded, color=loss_colors[band_idx], linewidth=0)
        gain_folded = np.clip(values - band_min, 0, band_height)
        ax.fill_between(x, 0, gain_folded, color=gain_colors[band_idx], linewidth=0)

    ax.set_ylabel(stock, fontsize=16, rotation=0, ha="right", va="center", labelpad=15, color=INK)
    ax.set_yticks([])
    ax.grid(True, axis="x", alpha=0.2, linewidth=0.8, color=INK_SOFT)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    is_last = idx == len(stocks) - 1
    ax.spines["bottom"].set_visible(is_last)
    ax.tick_params(axis="x", labelsize=14, bottom=is_last, labelbottom=is_last)

# X-axis formatting: labels only on the last row, every row shares the same ticks
last_ax = g.axes.flat[-1]
last_ax.set_xticklabels([f"Day {t}" for t in tick_positions])
last_ax.set_xlabel(f"{DAY}s ({df[DAY].nunique()}-day period)", fontsize=18, color=INK)

# Title + subtitle clarifying what the bands measure
g.fig.suptitle(
    "horizon-basic · python · seaborn · anyplot.ai", fontsize=18, y=0.98, va="top", fontweight="bold", color=INK
)
g.fig.text(0.5, 0.895, DEVIATION, ha="center", va="top", fontsize=13, color=INK_SOFT)

# Legend: gains on the top row, losses on the bottom row (matplotlib fills columns first)
legend_patches = []
for band_idx in range(N_BANDS):
    low, high = band_idx * band_height, (band_idx + 1) * band_height
    legend_patches.append(mpatches.Patch(color=gain_colors[band_idx], label=f"Gain {low:g}-{high:g} pp"))
    legend_patches.append(mpatches.Patch(color=loss_colors[band_idx], label=f"Loss {low:g}-{high:g} pp"))
g.fig.legend(
    handles=legend_patches,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.01),
    fontsize=15,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    ncol=N_BANDS,
    handlelength=1.4,
    handletextpad=0.5,
    columnspacing=1.3,
)

# Save
g.fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
