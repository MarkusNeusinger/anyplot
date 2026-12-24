""" anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: up days take brand green, down days matte red (finance semantics),
# the volume profile takes blue, a color neither candle uses
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_COLOR = IMPRINT_PALETTE[2]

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
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_SHARE = 0.70  # the value area grows until it holds this share of the volume
PRICE_UNIT = "USD"

# Columns: set these to your table's column names
DATE = "Trading day"  # role: date
OPEN = "Open (USD)"  # role: open
HIGH = "High (USD)"  # role: high
LOW = "Low (USD)"  # role: low
CLOSE = "Close (USD)"  # role: close
VOLUME = "Volume (shares)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("hotel_group_shares.csv")
# An invented listed hotel group through spring and summer: a rally into the booking season,
# a long sideways stretch, a sharp jump on strong summer bookings, then a slow fade
np.random.seed(42)
days = pd.bdate_range("2026-03-02", periods=96)
drift = np.concatenate([np.full(24, 0.30), np.zeros(34), np.full(6, 1.45), np.full(32, -0.16)])
noise = np.concatenate(
    [
        np.random.normal(0, 0.55, 24),
        np.random.normal(0, 0.40, 34),
        np.random.normal(0, 0.70, 6),
        np.random.normal(0, 0.55, 32),
    ]
)
closes = 41.5 + np.cumsum(drift + noise)
opens = np.concatenate([[41.3], closes[:-1] + np.random.normal(0, 0.18, 96)[1:]])
spread = np.abs(np.random.normal(0, 0.45, 96)) + 0.25
highs = np.maximum(opens, closes) + spread * np.random.uniform(0.3, 1.0, 96)
lows = np.minimum(opens, closes) - spread * np.random.uniform(0.3, 1.0, 96)
base_volume = np.concatenate([np.full(24, 1.6e6), np.full(34, 2.3e6), np.full(6, 4.6e6), np.full(32, 1.4e6)])
volumes = base_volume * np.random.lognormal(0, 0.25, 96)
df = pd.DataFrame(
    {
        DATE: days,
        OPEN: opens.round(2),
        HIGH: highs.round(2),
        LOW: lows.round(2),
        CLOSE: closes.round(2),
        VOLUME: volumes.round(-3),
    }
)

# Plot: reads only df and the constants above
bars = df.dropna(subset=[OPEN, HIGH, LOW, CLOSE])
edges = np.linspace(bars[LOW].min(), bars[HIGH].max(), N_BINS + 1)
mids = (edges[:-1] + edges[1:]) / 2
bin_height = edges[1] - edges[0]

# Spread each day's volume evenly from its low to its high and split it over the bins by overlap;
# a day whose low equals its high puts all of it into the bin holding that price (upper bin on an edge)
day_low = bars[LOW].to_numpy()[:, None]
day_high = bars[HIGH].to_numpy()[:, None]
day_volume = bars[VOLUME].fillna(0).to_numpy()
overlap = np.clip(np.minimum(day_high, edges[1:]) - np.maximum(day_low, edges[:-1]), 0, None)
day_range = (day_high - day_low).ravel()
shares = np.divide(overlap, day_range[:, None], out=np.zeros_like(overlap), where=day_range[:, None] > 0)
flat_bin = np.clip(np.searchsorted(edges, day_low.ravel(), side="right") - 1, 0, N_BINS - 1)
flat_days = day_range == 0
shares[flat_days, flat_bin[flat_days]] = 1.0
bin_volume = shares.T @ day_volume

# Point of control: the largest bin; a tie goes to the bin nearest the middle of the range, then the lower one
tied = np.flatnonzero(bin_volume == bin_volume.max())
poc = int(tied[np.argmin(np.abs(mids[tied] - (edges[0] + edges[-1]) / 2))])

# Value area: grow from the POC by the larger neighbour until the share is reached
low_bin, high_bin = poc, poc
total_volume = bin_volume.sum()
while bin_volume[low_bin : high_bin + 1].sum() < VALUE_AREA_SHARE * total_volume:
    above = bin_volume[high_bin + 1] if high_bin + 1 < N_BINS else -1.0
    below = bin_volume[low_bin - 1] if low_bin > 0 else -1.0
    closer_above = (high_bin + 1 - poc) <= (poc - low_bin + 1)
    if above > below or (above == below and closer_above):
        high_bin += 1
    else:
        low_bin -= 1
va_share = bin_volume[low_bin : high_bin + 1].sum() / total_volume
poc_price = mids[poc]

profile = pd.DataFrame({"Price": mids, "Volume": bin_volume / 1e6})
profile["Zone"] = np.where(
    profile.index == poc, "poc", np.where((profile.index >= low_bin) & (profile.index <= high_bin), "inside", "outside")
)

fig, (ax, ax_vp) = plt.subplots(1, 2, figsize=(8, 4.5), dpi=400, sharey=True, gridspec_kw={"width_ratios": [3.0, 1.15]})

# Candles: wick from low to high, body from open to close; a close equal to the open counts as up
is_up = bars[CLOSE] >= bars[OPEN]
candle_colors = np.where(is_up, UP_COLOR, DOWN_COLOR)
body_bottom = bars[[OPEN, CLOSE]].min(axis=1)
body_height = (bars[CLOSE] - bars[OPEN]).abs().clip(lower=bin_height * 0.04)
ax.vlines(bars[DATE], bars[LOW], bars[HIGH], colors=candle_colors, linewidth=0.9, zorder=3)
ax.bar(bars[DATE], body_height, bottom=body_bottom, width=0.7, color=candle_colors, linewidth=0, zorder=4)

# Volume profile: one bar per bin, value area stronger in tone, POC opaque with an ink outline
inside_alpha, outside_alpha = 0.8, 0.4
for zone, alpha, edge in (("outside", outside_alpha, "none"), ("inside", inside_alpha, "none"), ("poc", 1.0, INK)):
    sns.histplot(
        data=profile[profile["Zone"] == zone],
        y="Price",
        weights="Volume",
        bins=edges.tolist(),
        color=PROFILE_COLOR,
        alpha=alpha,
        edgecolor=edge,
        linewidth=1.0 if zone == "poc" else 0,
        ax=ax_vp,
    )

# POC line across the candles and the profile, labelled in the right margin
for axis in (ax, ax_vp):
    axis.axhline(poc_price, color=INK, linewidth=1.0, linestyle=(0, (4, 2)), zorder=5)
ax_vp.annotate(
    f"POC {poc_price:.2f} {PRICE_UNIT}",
    xy=(1.0, poc_price),
    xycoords=("axes fraction", "data"),
    xytext=(4, 0),
    textcoords="offset points",
    va="center",
    ha="left",
    fontsize=8,
    fontweight="bold",
    color=INK,
    annotation_clip=False,
)

# Style
title = "Harbourline Hotels Share · candlestick-volume-profile · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, loc="left")
ax.set_ylabel(f"Share price ({PRICE_UNIT})", fontsize=10)
ax.set_xlabel(DATE, fontsize=10)
ax.set_ylim(edges[0] - bin_height, edges[-1] + bin_height)
ax.set_xlim(bars[DATE].min() - pd.Timedelta(days=2), bars[DATE].max() + pd.Timedelta(days=2))
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.yaxis.grid(True, linewidth=0.6)
ax.tick_params(axis="both", labelsize=8, length=0)

ax_vp.set_xlabel("Volume (million shares)", fontsize=10)
ax_vp.set_ylabel("")
ax_vp.set_xlim(0, profile["Volume"].max() * 1.08)
ax_vp.tick_params(axis="both", labelsize=8, length=0)
ax_vp.tick_params(axis="y", left=False)
ax_vp.xaxis.grid(True, linewidth=0.6)
sns.despine(ax=ax)
sns.despine(ax=ax_vp, left=True)

handles = [
    Patch(facecolor=UP_COLOR, edgecolor="none", label="Up day (close ≥ open)"),
    Patch(facecolor=DOWN_COLOR, edgecolor="none", label="Down day"),
    Patch(
        facecolor=PROFILE_COLOR,
        edgecolor="none",
        alpha=inside_alpha,
        label=f"Value area · {va_share * 100:.1f} % of volume",
    ),
    Patch(facecolor=PROFILE_COLOR, edgecolor="none", alpha=outside_alpha, label="Outside value area"),
    Line2D([], [], color=INK, linewidth=1.0, linestyle=(0, (4, 2)), label="Point of control"),
]
fig.legend(
    handles=handles,
    loc="lower center",
    ncol=5,
    fontsize=8,
    frameon=False,
    bbox_to_anchor=(0.5, 0.01),
    handlelength=1.6,
    columnspacing=1.4,
)

# Save: fixed margins leave room for the legend row and the POC label in the right margin
fig.subplots_adjust(left=0.08, right=0.86, top=0.92, bottom=0.2, wspace=0.03)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
