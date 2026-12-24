""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator, MultipleLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — every bar takes it

# Constants
LABEL_ROOM = 0.25  # share of the lower part's top value kept free above the tallest small bar

# Columns: set these to your table's column names
FACULTY = "Faculty"  # role: category
FUNDING = "Third-party research funding (million EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("funding.csv")
df = pd.DataFrame(
    {
        FACULTY: [
            "Philosophy",
            "History",
            "Mathematics",
            "Computer Science",
            "Medicine",
            "Chemistry",
            "Physics",
            "Biology",
        ],
        FUNDING: [0.8, 1.6, 3.4, 5.3, 142.6, 7.6, 9.1, 6.2],
    }
)

# Plot: reads only df and the constants above
values = df[FUNDING].to_numpy(dtype=float)
present = np.sort(values[~np.isnan(values)])
gap_at = int(np.argmax(np.diff(present)))
low_max, high_min, high_max = present[gap_at], present[gap_at + 1], present[-1]

# One tick step for both parts, chosen from the small values
step = MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]).tick_values(0, low_max)
step = step[1] - step[0]
lower_limit = np.ceil(low_max * (1 + LABEL_ROOM) / step) * step
upper_limit = max(np.floor((high_min - 2 * step) / step) * step, lower_limit + step)
top = high_max + LABEL_ROOM * lower_limit

decimals = 0 if np.allclose(present, np.round(present)) else 1
x = np.arange(len(df))
names = ["\n".join(textwrap.wrap(str(name), 12)) for name in df[FACULTY]]
cut = values > lower_limit

fig, (ax_top, ax_low) = plt.subplots(
    2, 1, sharex=True, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, height_ratios=[top - upper_limit, lower_limit]
)
fig.subplots_adjust(left=0.1, right=0.98, top=0.86, bottom=0.15, hspace=0.16)

for ax, (y0, y1) in ((ax_top, (upper_limit, top)), (ax_low, (0, lower_limit))):
    ax.set_facecolor(PAGE_BG)
    ax.bar(x, values, width=0.62, color=BRAND, zorder=2)
    ax.set_ylim(y0, y1)
    ax.yaxis.set_major_locator(MultipleLocator(step))
    ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)
    ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, length=0, pad=6)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines["left"].set_color(INK_SOFT)
    ax.spines["left"].set_linewidth(1.0)

ax_top.spines["bottom"].set_visible(False)
ax_top.tick_params(axis="x", bottom=False)
ax_low.spines["bottom"].set_color(INK_SOFT)
ax_low.set_xticks(x, names)
ax_low.tick_params(axis="x", labelsize=8, colors=INK_SOFT, length=0, pad=6)

# Break marks: the same slash on the axis line and on each cut bar, at both cut ends
slash_marker = [(-1, -1), (1, 1)]
for ax, edge in ((ax_low, 1.0), (ax_top, 0.0)):
    ax.plot(
        [0],
        [edge],
        transform=ax.transAxes,
        marker=slash_marker,
        markersize=10,
        linestyle="none",
        color=INK_SOFT,
        mec=INK_SOFT,
        mew=1.4,
        clip_on=False,
        zorder=4,
    )
    edge_y = lower_limit if ax is ax_low else upper_limit
    ax.plot(
        x[cut],
        np.full(cut.sum(), edge_y),
        marker=slash_marker,
        markersize=10,
        linestyle="none",
        color=INK_SOFT,
        mec=INK_SOFT,
        mew=1.4,
        clip_on=False,
        zorder=4,
    )

# Value labels: on top of every bar, on the upper piece for a cut bar, 0 on the baseline
for xi, value, is_cut in zip(x, values, cut, strict=True):
    if np.isnan(value):
        continue
    ax = ax_top if is_cut else ax_low
    ax.annotate(
        f"{value:,.{decimals}f}",
        xy=(xi, value),
        xytext=(0, 4),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8,
        color=INK,
        fontweight="medium",
        zorder=5,
    )

# Style
title = "bar-broken-axis · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=12, fontweight="medium", color=INK, x=0.54, y=0.965)
fig.text(
    0.54,
    0.895,
    f"Axis skips {lower_limit:,g} to {upper_limit:,g}",
    ha="center",
    fontsize=9,
    color=INK_MUTED,
    style="italic",
)
fig.supylabel(FUNDING, fontsize=10, color=INK, x=0.015)
ax_low.set_xlabel(FACULTY, fontsize=10, color=INK, labelpad=6)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
