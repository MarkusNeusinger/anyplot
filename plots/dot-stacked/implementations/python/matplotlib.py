""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 84/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
COARSE_SHARE = 0.5  # values repeat often enough to stack per value when distinct values are at most this share of rows
TARGET_BINS = 24  # number of equal bins across the range when values rarely repeat
UNIT_WORD = "nights"  # unit named in the bin-width note
DOT_NOTE = "One dot is one booking"

# Columns: set these to your table's column names
NIGHTS = "Length of stay (nights)"  # role: value
PROPERTY = "Property"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("bookings.csv")
np.random.seed(42)
city_stays = np.random.choice([1, 2, 3, 4, 5, 6, 8], size=42, p=[0.22, 0.30, 0.22, 0.12, 0.07, 0.04, 0.03])
resort_stays = np.random.choice(
    [3, 4, 5, 6, 7, 8, 10, 11, 14], size=35, p=[0.05, 0.08, 0.08, 0.06, 0.34, 0.05, 0.08, 0.06, 0.20]
)
df = pd.DataFrame(
    {
        NIGHTS: np.concatenate([city_stays, resort_stays, [21]]),
        PROPERTY: ["Harbour Street Hotel"] * 42 + ["Palm Cove Beach Resort"] * 36,
    }
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[NIGHTS, PROPERTY])
values = data[NIGHTS].astype(float).to_numpy()
distinct = np.unique(np.round(values, 9))

# Bins: one stack per value when values repeat, otherwise equal bins (a border value goes right)
coarse = len(distinct) <= COARSE_SHARE * len(values) and len(distinct) > 1
if coarse:
    bin_width = float(np.min(np.diff(distinct)))
    origin = distinct[0] - bin_width / 2
else:
    raw = max(np.ptp(values), 1e-9) / TARGET_BINS
    magnitude = 10 ** np.floor(np.log10(raw))
    bin_width = float(magnitude * min(m for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw))
    origin = np.floor(values.min() / bin_width) * bin_width
data = data.assign(bin=np.floor((values - origin) / bin_width + 1e-9).astype(int))

per_group = [(str(g), rows.groupby("bin").size()) for g, rows in data.groupby(PROPERTY, sort=False)]
groups = [g for g, _ in per_group]
counts = [c for _, c in per_group]
tallest = [int(c.max()) for c in counts]

# Figure geometry: one x unit and one y unit take the same number of pixels, so dots stay round
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
left, right, bottom, top = 0.04, 0.97, 0.13, 0.84
fig.subplots_adjust(left=left, right=right, bottom=bottom, top=top)
ax = fig.add_subplot(111)
ax.set_facecolor(PAGE_BG)

x_min = origin - bin_width
x_max = origin + (data["bin"].max() + 2) * bin_width
axes_w_in = 8 * (right - left)
axes_h_in = 4.5 * (top - bottom)
units_per_inch = (x_max - x_min) / axes_w_in
y_span = axes_h_in * units_per_inch

label_band = 0.30 * units_per_inch  # room below each baseline for its group label
top_pad = 0.10 * units_per_inch
dot = min(bin_width, (y_span - len(groups) * (label_band + top_pad)) / sum(tallest))

dot_points = dot / units_per_inch * 72
edge = max(0.4, dot_points * 0.05)

baseline = 0.0
for i in reversed(range(len(groups))):
    baseline += label_band
    color = IMPRINT_PALETTE[i]
    stacks = counts[i]
    xs = np.repeat(origin + (stacks.index.to_numpy() + 0.5) * bin_width, stacks.to_numpy())
    ys = baseline + dot * (np.concatenate([np.arange(c) for c in stacks.to_numpy()]) + 0.5)
    ax.scatter(xs, ys, s=dot_points**2, color=color, edgecolors=PAGE_BG, linewidths=edge, zorder=3)
    ax.plot([x_min, x_max], [baseline, baseline], color=INK_SOFT, linewidth=1.0, zorder=2)
    ax.text(
        x_min + 0.15 * bin_width,
        baseline - 0.05 * units_per_inch,
        f"{groups[i]} (n = {stacks.sum()})",
        ha="left",
        va="top",
        fontsize=10,
        color=INK,
        fontweight="semibold",
    )
    baseline += tallest[i] * dot + top_pad

ax.set_xlim(x_min, x_max)
ax.set_ylim(0, y_span)

# Style
title = "dot-stacked · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=22)
note = DOT_NOTE if coarse else f"{DOT_NOTE} · Bin width: {bin_width:g} {UNIT_WORD}"
ax.text(0.5, 1.015, note, transform=ax.transAxes, ha="center", va="bottom", fontsize=9, color=INK_MUTED, style="italic")
ax.set_xlabel(NIGHTS, fontsize=10, color=INK)
ax.xaxis.set_major_locator(MaxNLocator(nbins=24, steps=[1, 2, 5, 10]))
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="y", left=False, labelleft=False)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)
ax.spines["bottom"].set_position(("data", 0))

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
