""" anyplot.ai
horizon-basic: Horizon Chart
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-31
"""

import os

import matplotlib.dates as mdates
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter1d


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BANDS = 3  # equal-width bands per polarity; a higher band is a stronger opaque color
BAND_NAMES = ["Low", "Mid", "High"]
# imprint_div: red pole - page color - blue pole; band colors are read from it at 1/3, 2/3 and the full way out
imprint_div = LinearSegmentedColormap.from_list("imprint_div", [(0, "#AE3030"), (0.5, PAGE_BG), (1, "#4467A3")])
BAND_STEPS = np.arange(1, N_BANDS + 1) / N_BANDS
POS_COLORS = [imprint_div(0.5 + 0.5 * f) for f in BAND_STEPS]  # above the baseline: blue
NEG_COLORS = [imprint_div(0.5 - 0.5 * f) for f in BAND_STEPS]  # below the baseline: red

# Columns: set these to your table's column names
TIME = "Time (Hour of Day)"  # role: date
VALUE = "Normalized value"  # role: value
SERIES = "Metric"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("metrics.csv")
# 8 server metrics over 24 hours, sampled every 5 minutes, with daily cycles and localized spikes.
np.random.seed(42)
hours = pd.date_range("2024-01-15", periods=288, freq="5min")
series_names = ["CPU Load", "Memory", "Network I/O", "Disk I/O", "Requests/s", "Latency", "Queue Depth", "Threads"]
n_points = len(hours)
rows = []
for i, name in enumerate(series_names):
    base = np.sin(np.linspace(0, 2 * np.pi, n_points) + i * np.pi / 4) * 0.5
    noise = gaussian_filter1d(np.random.randn(n_points), sigma=4) * 0.45
    spikes = np.zeros(n_points)
    if i % 2 == 0:
        t = np.arange(n_points)
        width = n_points / 48  # ~30-minute-wide bump at 5-minute resolution
        for center in np.random.choice(n_points, 4, replace=False):
            magnitude = np.random.uniform(0.7, 1.2) * (1 if np.random.random() > 0.3 else -1)
            spikes += magnitude * np.exp(-0.5 * ((t - center) / width) ** 2)
    rows.append(pd.DataFrame({TIME: hours, VALUE: np.clip(base + noise + spikes, -1.5, 1.5), SERIES: name}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
groups = list(df.groupby(SERIES, sort=False))
n_series = len(groups)

fig, axes = plt.subplots(n_series, 1, figsize=(8, 4.5), dpi=400, sharex=True, squeeze=False, facecolor=PAGE_BG)
axes = axes.ravel()
fig.subplots_adjust(hspace=0.10, top=0.865, bottom=0.115, left=0.065, right=0.84)

band_edges = np.linspace(0, 1, N_BANDS + 1)
# One scale for every row: a band covers the same value range, and a color the same magnitude, in all rows
shared_scale = max(np.nanmax(np.abs(df[VALUE].to_numpy())), 0.01)
for ax, (name, rows_of) in zip(axes, groups, strict=True):
    ax.set_facecolor(PAGE_BG)
    x = rows_of[TIME]
    values = rows_of[VALUE].to_numpy()
    normalized = values / shared_scale

    for band_idx in range(N_BANDS):
        lower, upper = band_edges[band_idx], band_edges[band_idx + 1]
        pos_folded = np.clip(np.clip(normalized, 0, None) - lower, 0, upper - lower)
        ax.fill_between(x, 0, pos_folded, color=POS_COLORS[band_idx], linewidth=0)
        neg_folded = np.clip(np.clip(-normalized, 0, None) - lower, 0, upper - lower)
        ax.fill_between(x, 0, neg_folded, color=NEG_COLORS[band_idx], linewidth=0)

    ax.set_ylim(0, 1 / N_BANDS + 0.05)
    ax.set_xlim(x.min(), x.max())
    ax.set_yticks([])

    # Series label with a background-matched stroke so it stays legible over a band
    ax.text(
        1.015,
        0.5,
        name,
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        va="center",
        ha="left",
        color=INK,
        path_effects=[pe.withStroke(linewidth=2, foreground=PAGE_BG)],
    )

    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="x", length=0)

# Shared time axis on the bottom row only
bottom_ax = axes[-1]
bottom_ax.spines["bottom"].set_visible(True)
bottom_ax.spines["bottom"].set_color(INK_SOFT)
bottom_ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT, length=3)
bottom_ax.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 3)))
bottom_ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
bottom_ax.set_xlabel(TIME, fontsize=10, color=INK)

fig.suptitle("horizon-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", y=0.978, color=INK)

# Legend: band intensity for each polarity
legend_elements = [
    plt.Rectangle((0, 0), 1, 1, facecolor=colors[i], label=f"{band} {sign}")
    for colors, sign in ((POS_COLORS, "+"), (NEG_COLORS, "−"))
    for i, band in enumerate(BAND_NAMES)
]
leg = fig.legend(
    handles=legend_elements,
    loc="upper center",
    ncol=2 * N_BANDS,
    fontsize=8,
    frameon=True,
    bbox_to_anchor=(0.46, 0.928),
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
plt.setp(leg.get_texts(), color=INK_SOFT)

# bbox_inches MUST stay default (None) - "tight" silently crops the 3200x1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
