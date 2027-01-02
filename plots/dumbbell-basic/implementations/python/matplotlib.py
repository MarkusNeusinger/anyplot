"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Created: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MultipleLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — start dots take position 1, end dots position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
LATITUDE = "Latitude"  # role: category
SHORTEST = "Shortest day"  # role: start_value
LONGEST = "Longest day"  # role: end_value
VALUE_LABEL = "Day length (hours)"

# Data: replace this block with your own table, for example df = pd.read_csv("day_length.csv")
# Day length from sunrise to sunset (sun's centre 0.833° below the horizon) on the solstices
lat = np.arange(60, -1, -5)
sun_alt = np.sin(np.radians(-0.833))


def day_length(latitude, declination):
    cos_h = (sun_alt - np.sin(np.radians(latitude)) * np.sin(np.radians(declination))) / (
        np.cos(np.radians(latitude)) * np.cos(np.radians(declination))
    )
    return 2 * np.degrees(np.arccos(cos_h)) / 15


df = pd.DataFrame(
    {
        LATITUDE: [f"{v}° N" if v else "Equator" for v in lat],
        SHORTEST: day_length(lat, -23.44).round(1),
        LONGEST: day_length(lat, 23.44).round(1),
    }
)

# Plot: reads only df and the constants above
df = df.assign(change=df[LONGEST] - df[SHORTEST])
y = np.arange(len(df))

# Canonical 3200 × 1800 px landscape canvas — figsize=(8,4.5), dpi=400
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Connector spanning exactly the gap between the dots: 14 px wide at 400 dpi
ax.hlines(y, df[SHORTEST], df[LONGEST], color=INK_SOFT, linewidth=14 * 72 / 400, alpha=0.5, zorder=1)

# Dots; edgecolors=PAGE_BG gives theme-adaptive halos. Where both values tie, the second dot is smaller
tied = df["change"].abs() < 0.05
ax.scatter(
    df[SHORTEST], y, s=120, color=IMPRINT_PALETTE[0], zorder=3, edgecolors=PAGE_BG, linewidths=1.5, label=SHORTEST
)
ax.scatter(
    df[LONGEST],
    y,
    s=np.where(tied, 40, 120),
    color=IMPRINT_PALETTE[1],
    zorder=4,
    edgecolors=PAGE_BG,
    linewidths=1.5,
    label=LONGEST,
)

# Difference label beside the second dot; left of the pair when the value falls
for i, change in enumerate(df["change"]):
    falls = change < 0
    edge = df.loc[i, [SHORTEST, LONGEST]].min() if falls else df.loc[i, [SHORTEST, LONGEST]].max()
    ax.annotate(
        f"{change:+.1f} h".replace("-", "−"),
        xy=(edge, i),
        xytext=(-12 if falls else 12, 0),
        textcoords="offset points",
        fontsize=8,
        color=INK_MUTED,
        va="center",
        ha="right" if falls else "left",
    )

# Axes: row 0 on top, round ticks around all dots, a free band above the first row for the legend
ax.set_yticks(y, df[LATITUDE])
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_ylim(len(df) - 0.5, -2.0)
low = df[[SHORTEST, LONGEST]].min().min()
high = df[[SHORTEST, LONGEST]].max().max()
ax.set_xlim(np.floor(low / 2) * 2 - 1, np.ceil(high / 2) * 2 + 2)
ax.xaxis.set_major_locator(MultipleLocator(2))

title = "Day Length by Latitude · dumbbell-basic · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK)
ax.set_xlabel(VALUE_LABEL, fontsize=10, color=INK)
ax.set_ylabel(LATITUDE, fontsize=10, color=INK)

# Spines: L-shaped (top + right removed)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Subtle x-axis grid
ax.xaxis.grid(True, color=INK, alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)

leg = ax.legend(fontsize=8, loc="upper left", ncol=2, frameon=True, markerscale=0.8)
for handle in leg.legend_handles:
    handle.set_sizes([120])
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Explicit margins — do NOT use bbox_inches='tight' on savefig (shrinks canvas)
fig.subplots_adjust(left=0.13, right=0.95, top=0.92, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
