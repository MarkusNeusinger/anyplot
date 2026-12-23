""" anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.transforms import blended_transform_factory


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SCALE_MIN = 1  # low end of the semantic differential rating scale
SCALE_MAX = 7  # high end of the scale
NEUTRAL = (SCALE_MIN + SCALE_MAX) / 2  # neutral middle of the scale
MARKERS = ["o", "s", "D", "^", "v", "P", "X", "h"]  # one shape per group, so close markers stay apart

# Columns: set these to your table's column names
ITEM_ORDER = "Item order"  # role: item_order
LEFT_POLE = "Left pole"  # role: left_pole
RIGHT_POLE = "Right pole"  # role: right_pole
CARRIER = "Freight carrier"  # role: group
MEAN_RATING = "Mean rating (1 to 7)"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
pairs = [
    ("unreliable", "reliable"),
    ("slow", "fast"),
    ("expensive", "affordable"),
    ("opaque tracking", "transparent tracking"),
    ("rigid", "flexible"),
    ("careless handling", "careful handling"),
    ("unhelpful staff", "helpful staff"),
    ("outdated", "modern"),
    ("regional", "global"),
    ("complicated booking", "simple booking"),
]
means = {
    "Kestrel Freight": [6.1, 5.4, 2.8, 5.9, 3.6, 5.7, 5.2, 5.8, 6.3, 4.9],
    "Northvale Haulage": [4.3, 3.7, 5.6, 2.9, 5.8, 4.5, 6.0, 3.1, 2.4, 3.8],
    "Brightline Cargo": [5.2, 6.2, 4.1, 5.5, 4.4, 3.4, 4.1, 6.0, 4.2, 6.1],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: i + 1, LEFT_POLE: left, RIGHT_POLE: right, CARRIER: carrier, MEAN_RATING: ratings[i]}
        for carrier, ratings in means.items()
        for i, (left, right) in enumerate(pairs)
    ]
)

# Plot: reads only df and the constants above
poles = df.drop_duplicates(ITEM_ORDER).sort_values(ITEM_ORDER)
rows = poles[ITEM_ORDER].to_numpy()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Row guides and the neutral middle, all fainter than the profiles
for row in rows:
    ax.axhline(row, color=INK, alpha=0.08, linewidth=0.6, zorder=1)
ax.axvline(NEUTRAL, color=INK_MUTED, linestyle=(0, (4, 3)), linewidth=1.0, alpha=0.8, zorder=2)
ax.text(
    NEUTRAL,
    1.01,
    "neutral",
    transform=blended_transform_factory(ax.transData, ax.transAxes),
    ha="center",
    va="bottom",
    fontsize=7,
    color=INK_MUTED,
    style="italic",
)

# One profile per carrier: a marker on every row, joined top to bottom by straight segments
for i, (carrier, group) in enumerate(df.groupby(CARRIER, sort=False)):
    profile = group.sort_values(ITEM_ORDER)
    ax.plot(
        profile[MEAN_RATING],
        profile[ITEM_ORDER],
        color=IMPRINT_PALETTE[i],
        linewidth=2.0,
        marker=MARKERS[i],
        markersize=9 - 1.2 * i,  # later groups draw smaller on top, so coinciding markers stay visible
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
        label=carrier,
        zorder=3 + i,
    )

# Scale: seven points shared by all rows
ax.set_xlim(SCALE_MIN - 0.25, SCALE_MAX + 0.25)
ax.set_xticks(np.arange(SCALE_MIN, SCALE_MAX + 1))
ax.set_xlabel(MEAN_RATING, fontsize=9, color=INK)
ax.xaxis.grid(True, color=INK, alpha=0.10, linewidth=0.6)
ax.set_axisbelow(True)

# Word pairs: low-end word on the left, high-end word on the right of each row
ax.set_ylim(poles[ITEM_ORDER].max() + 0.6, poles[ITEM_ORDER].min() - 0.6)
ax.set_yticks(rows, poles[LEFT_POLE])
right_axis = ax.secondary_yaxis("right")
right_axis.set_yticks(rows, poles[RIGHT_POLE])
for axis in (ax, right_axis):
    axis.tick_params(axis="y", length=0, pad=6, labelsize=8, labelcolor=INK)
    for spine in axis.spines.values():
        spine.set_visible(False)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.spines["bottom"].set_visible(True)
ax.spines["bottom"].set_color(INK_SOFT)

title = "profile-semantic-differential · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, x=0.5, y=0.965, fontsize=title_fontsize, fontweight="medium", color=INK)

leg = ax.legend(
    title=CARRIER,
    fontsize=8,
    title_fontsize=8,
    loc="lower center",
    bbox_to_anchor=(0.5, 1.07),
    ncol=len(df[CARRIER].unique()),
    frameon=True,
    borderaxespad=0,
    handlelength=2.4,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.6)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

fig.subplots_adjust(left=0.2, right=0.8, top=0.8, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
