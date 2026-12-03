"""anyplot.ai
horizon-basic: Horizon Chart
Library: seaborn 0.13.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — blue (gain) vs. matte red (loss) diverging pair; both are
# CVD-distinguishable, unlike a green/red pairing that deuteranopes/protanopes
# cannot tell apart.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
GAIN_BASE = IMPRINT_PALETTE[2]  # blue
LOSS_BASE = IMPRINT_PALETTE[4]  # matte red — semantic anchor for loss

# Column constants
DAY = "Trading day"  # role: date
SECTOR = "Sector"  # role: series
DEVIATION = "Deviation from 20-day average (pp)"  # role: value

# Data - sector deviations from the 20-day moving average over 120 trading days
trading_days = 120
x_axis = np.linspace(0, 1, trading_days)

frames = []
for sector_idx, sector in enumerate(["TECH", "FINANCE", "ENERGY", "HEALTHCARE", "RETAIL"]):
    rng = np.random.default_rng(42 + sector_idx)
    if sector == "TECH":
        values = 8 * np.sin(4 * np.pi * x_axis) + 3 + rng.normal(0, 5, trading_days)
    elif sector == "FINANCE":
        spikes = rng.choice([-8, 0, 8], trading_days, p=[0.15, 0.7, 0.15])
        values = rng.normal(0, 6, trading_days) + spikes
    elif sector == "ENERGY":
        values = -5 + np.linspace(-5, 5, trading_days) + rng.normal(0, 4, trading_days)
    elif sector == "HEALTHCARE":
        values = 6 * np.cos(3 * np.pi * x_axis) + rng.normal(0, 4, trading_days)
    else:
        values = np.linspace(-8, 8, trading_days) + rng.normal(0, 3, trading_days)
    frames.append(pd.DataFrame({DAY: np.arange(trading_days), SECTOR: sector, DEVIATION: np.clip(values, -15, 15)}))

df = pd.concat(frames, ignore_index=True)

# Plot
sectors = list(df[SECTOR].unique())
n_days = df[DAY].nunique()

# Horizon chart parameters — 3 intensity bands per polarity, generated from the
# Imprint gain/loss anchors via seaborn's own sequential-palette builder.
n_bands = 3
band_height = np.ceil(df[DEVIATION].abs().max() / n_bands)
gain_colors = sns.light_palette(GAIN_BASE, n_colors=n_bands + 1)[1:]
loss_colors = sns.light_palette(LOSS_BASE, n_colors=n_bands + 1)[1:]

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

# One row per sector via seaborn's FacetGrid, hand-filled with folded
# horizon bands (see prompts/library/seaborn.md "Canvas — hard rule")
g = sns.FacetGrid(df, row=SECTOR, row_order=sectors, sharex=True, sharey=True, despine=True)
g.fig.set_size_inches(8, 4.5)
g.fig.set_dpi(400)
g.fig.subplots_adjust(hspace=0.06, top=0.82, bottom=0.34, left=0.24, right=0.97)
g.set_titles("")

tick_positions = np.arange(0, df[DAY].max() + 1, 20)
tick_labels = [f"Day {i}" for i in tick_positions]

for idx, (sector, ax) in enumerate(zip(sectors, g.axes.flat, strict=True)):
    sector_data = df[df[SECTOR] == sector]
    x = sector_data[DAY].to_numpy()
    values = sector_data[DEVIATION].to_numpy()

    ax.set_xlim(x.min(), x.max() + 1)
    ax.set_ylim(0, band_height)
    ax.set_xticks(tick_positions)

    gain_vals = np.maximum(values, 0)
    loss_vals = np.abs(np.minimum(values, 0))

    for band_idx in range(n_bands):
        band_min = band_idx * band_height

        loss_folded = np.clip(loss_vals - band_min, 0, band_height)
        loss_mask = (loss_vals > band_min) & (values < 0)
        ax.fill_between(
            x, 0, np.where(loss_mask, loss_folded, np.nan), color=loss_colors[band_idx], alpha=0.95, linewidth=0
        )

        gain_folded = np.clip(gain_vals - band_min, 0, band_height)
        gain_mask = (gain_vals > band_min) & (values > 0)
        ax.fill_between(
            x, 0, np.where(gain_mask, gain_folded, np.nan), color=gain_colors[band_idx], alpha=0.95, linewidth=0
        )

    ax.set_ylabel(sector, fontsize=16, rotation=0, ha="right", va="center", labelpad=15, color=INK)
    ax.set_yticks([])
    ax.grid(True, axis="x", alpha=0.2, linewidth=0.8, color=INK_SOFT)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_visible(idx == len(sectors) - 1)
    is_last = idx == len(sectors) - 1
    ax.tick_params(axis="x", labelsize=14, bottom=is_last, labelbottom=is_last)

# X-axis formatting — labels/ticklabels only on the last facet, but every facet
# shares the same tick_positions (set above) so gridlines align vertically across rows
last_ax = g.axes.flat[-1]
last_ax.set_xticklabels(tick_labels)
last_ax.set_xlabel(f"Trading days ({n_days}-day period)", fontsize=18, color=INK)

# Title + subtitle clarifying what the bands measure
g.fig.suptitle(
    "horizon-basic · python · seaborn · anyplot.ai", fontsize=18, y=0.98, va="top", fontweight="bold", color=INK
)
g.fig.text(
    0.5,
    0.895,
    "Deviation from 20-Day Moving Average (percentage points)",
    ha="center",
    va="top",
    fontsize=13,
    color=INK_SOFT,
)

# Legend — gains on the top row, losses on the bottom row, anchored below the x-axis label
bounds = [(i * band_height, (i + 1) * band_height) for i in range(n_bands)]
legend_patches = [
    mpatches.Patch(color=colors[i], label=f"{kind} {lo:.0f}-{hi:.0f} pp")
    for i, (lo, hi) in enumerate(bounds)
    for kind, colors in (("Gain", gain_colors), ("Loss", loss_colors))
]
g.fig.legend(
    handles=legend_patches,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.01),
    fontsize=15,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    ncol=3,
    handlelength=1.4,
    handletextpad=0.5,
    columnspacing=1.3,
)

# Save
g.fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
