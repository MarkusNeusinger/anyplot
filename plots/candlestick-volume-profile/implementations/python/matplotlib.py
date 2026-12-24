""" anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.ticker import EngFormatter


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: up days take the brand green, down days the matte red (finance semantic
# exception), the profile takes lavender, which is neither candle color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_COLOR = IMPRINT_PALETTE[1]

# Constants
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_SHARE = 0.70  # the value area grows until it holds this share of the volume
PRICE_UNIT = "USD/t CO₂e"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open"  # role: open
HIGH = "High"  # role: high
LOW = "Low"  # role: low
CLOSE = "Close"  # role: close
VOLUME = "Volume (contracts)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("carbon_credits.csv")
# An invented forest-conservation carbon credit contract over about four months:
# a climb, a long sideways stretch, a sharp sell-off and a partial recovery
np.random.seed(42)
dates = pd.bdate_range("2024-03-04", periods=90)
drift = np.concatenate([np.full(22, 0.09), np.full(30, 0.0), np.full(8, -0.42), np.full(30, 0.05)])
noise = np.concatenate([np.full(22, 0.22), np.full(30, 0.16), np.full(8, 0.35), np.full(30, 0.22)])
closes = 18.6 + np.cumsum(drift + np.random.normal(0, 1, 90) * noise)
opens = np.concatenate([[18.5], closes[:-1]]) + np.random.normal(0, 0.06, 90)
spread = np.abs(np.random.normal(0, 1, 90)) * noise * 0.9 + 0.08
volumes = np.random.lognormal(np.log(5200), 0.3, 90) * (1 + 1.6 * (np.abs(drift) > 0.3))
df = pd.DataFrame(
    {
        DATE: dates,
        OPEN: opens.round(2),
        HIGH: (np.maximum(opens, closes) + spread * np.random.uniform(0.3, 1, 90)).round(2),
        LOW: (np.minimum(opens, closes) - spread * np.random.uniform(0.3, 1, 90)).round(2),
        CLOSE: closes.round(2),
        VOLUME: volumes.round(-1),
    }
)

# Plot: volume by price — each day's volume spread evenly from its low to its high
edges = np.linspace(df[LOW].min(), df[HIGH].max(), N_BINS + 1)
mids = (edges[:-1] + edges[1:]) / 2
bin_height = edges[1] - edges[0]
lows = df[LOW].to_numpy(dtype=float)[:, None]
highs = df[HIGH].to_numpy(dtype=float)[:, None]
day_volume = df[VOLUME].to_numpy(dtype=float)
overlap = np.clip(np.minimum(highs, edges[1:]) - np.maximum(lows, edges[:-1]), 0, None)
span = (highs - lows)[:, 0]
share = np.divide(overlap, span[:, None], out=np.zeros_like(overlap), where=span[:, None] > 0)
flat = span == 0
flat_bin = np.clip(np.searchsorted(edges, lows[flat, 0], side="right") - 1, 0, N_BINS - 1)
share[np.flatnonzero(flat), flat_bin] = 1.0
profile = np.nansum(share * day_volume[:, None], axis=0)
total = profile.sum()

# Point of control: largest bin; a tie goes to the bin nearest the range middle, then the lower one
top_bins = np.flatnonzero(profile == profile.max())
poc = top_bins[np.argmin(np.abs(mids[top_bins] - mids.mean()))]

# Value area: grow one bin at a time from the POC toward the larger neighbour until 70 % is reached
lo, hi = poc, poc
inside = profile[poc]
while inside < VALUE_AREA_SHARE * total and (lo > 0 or hi < N_BINS - 1):
    below = profile[lo - 1] if lo > 0 else -np.inf
    above = profile[hi + 1] if hi < N_BINS - 1 else -np.inf
    near_above = (hi + 1 - poc) <= (poc - lo + 1)
    if above > below or (above == below and near_above):
        hi += 1
        inside += profile[hi]
    else:
        lo -= 1
        inside += profile[lo]
in_value_area = (np.arange(N_BINS) >= lo) & (np.arange(N_BINS) <= hi)

# Figure: candles on the left, the profile in its own strip on the shared price axis
fig, (ax, ax_p) = plt.subplots(
    1, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, sharey=True, gridspec_kw={"width_ratios": [2.5, 1]}
)
fig.subplots_adjust(left=0.08, right=0.89, top=0.9, bottom=0.12, wspace=0.03)
for axis in (ax, ax_p):
    axis.set_facecolor(PAGE_BG)

# Candles: wick from low to high, body from open to close; a close equal to the open counts as up
is_up = df[CLOSE] >= df[OPEN]
candle_colors = np.where(is_up, UP_COLOR, DOWN_COLOR)
body_low = np.minimum(df[OPEN], df[CLOSE])
body_height = (df[CLOSE] - df[OPEN]).abs().clip(lower=bin_height * 0.04)
day_step = df[DATE].diff().dt.days.min()
ax.vlines(df[DATE], df[LOW], df[HIGH], colors=candle_colors, linewidth=0.9, zorder=2)
ax.bar(df[DATE], body_height, bottom=body_low, width=0.7 * day_step, color=candle_colors, linewidth=0, zorder=3)

# Profile bars: each covers exactly its bin, value area stronger in tone, POC outlined
bar_alpha = np.where(in_value_area, 0.85, 0.32)
bars = ax_p.barh(
    mids, profile, height=bin_height, color=PROFILE_COLOR, edgecolor=PAGE_BG, linewidth=0.4, align="center"
)
for bar, alpha in zip(bars, bar_alpha, strict=True):
    bar.set_alpha(alpha)
bars[poc].set_alpha(1.0)
bars[poc].set_edgecolor(INK)
bars[poc].set_linewidth(1.0)
bars[poc].set_zorder(3)

# POC line across the candles and the profile, labeled in the right margin
for axis in (ax, ax_p):
    axis.axhline(mids[poc], color=INK, linewidth=1.0, linestyle=(0, (4, 2)), alpha=0.8, zorder=4)
ax_p.annotate(
    f"POC\n{mids[poc]:.2f}\n{PRICE_UNIT}",
    xy=(1.0, mids[poc]),
    xycoords=("axes fraction", "data"),
    xytext=(6, 0),
    textcoords="offset points",
    ha="left",
    va="center",
    fontsize=8,
    color=INK,
    fontweight="bold",
)

# Style
title = "Forest Carbon Credits · candlestick-volume-profile · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, x=0.485, y=0.965)
ax.set_ylabel(f"Price ({PRICE_UNIT})", fontsize=10, color=INK)
ax.set_xlabel(DATE, fontsize=10, color=INK)
ax_p.set_xlabel(VOLUME, fontsize=10, color=INK)
ax.set_ylim(edges[0] - bin_height, edges[-1] + bin_height)
ax.set_xlim(df[DATE].min() - pd.Timedelta(days=2), df[DATE].max() + pd.Timedelta(days=2))
ax_p.set_xlim(0, profile.max() * 1.1)
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax_p.xaxis.set_major_formatter(EngFormatter(sep=""))
ax_p.xaxis.set_major_locator(plt.MaxNLocator(nbins=3))
for axis in (ax, ax_p):
    axis.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    for side in ("left", "bottom"):
        axis.spines[side].set_color(INK_SOFT)
    axis.yaxis.grid(True, alpha=0.12, linewidth=0.6, color=INK)
ax_p.tick_params(axis="y", left=False)
ax_p.spines["left"].set_visible(False)

handles = [
    Patch(facecolor=UP_COLOR, label="Up day (close ≥ open)"),
    Patch(facecolor=DOWN_COLOR, label="Down day"),
    Patch(facecolor=PROFILE_COLOR, alpha=0.85, label=f"Value area {inside / total:.1%} of volume"),
    Patch(facecolor=PROFILE_COLOR, alpha=0.32, label="Volume outside value area"),
    Patch(facecolor=PROFILE_COLOR, edgecolor=INK, linewidth=1.0, label="Point of control (POC)"),
]
leg = ax.legend(handles=handles, fontsize=8, loc="best", frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
