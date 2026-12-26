"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Created: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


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
HOURS_LABEL = "Day length (hours)"

# Data: sunrise-to-sunset day length at the winter and summer solstice, from the sunrise equation
# (solar disc upper limb at -0.833°, solstice declination 23.44°); replace with your own table
lat = np.arange(60, -1, -5)
phi = np.radians(lat)
dec = np.radians(23.44)


def day_hours(declination):
    cos_h = (np.sin(np.radians(-0.833)) - np.sin(phi) * np.sin(declination)) / (np.cos(phi) * np.cos(declination))
    return 24 / np.pi * np.arccos(cos_h)


short_day = day_hours(-dec)
long_day = day_hours(dec)
df = pd.DataFrame(
    {
        LATITUDE: [f"{v}° N" if v else "Equator" for v in lat],
        SHORTEST: np.round(short_day, 1),
        LONGEST: np.round(long_day, 1),
    }
)

# Plot: reads only df and the constants above; rows keep the table order, first row on top
y = np.arange(len(df))
change = df[LONGEST] - df[SHORTEST]
tied = np.isclose(df[SHORTEST], df[LONGEST])

# Canonical 3200 × 1800 px landscape canvas — figsize=(8,4.5), dpi=400
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Connector spans exactly the gap between the dots: 45 px at 400 dpi, butt ends at the dot centres
ax.hlines(y, df[SHORTEST], df[LONGEST], color=INK_SOFT, linewidth=45 / 400 * 72, alpha=0.5, zorder=1, capstyle="butt")

# Dots; edgecolors=PAGE_BG gives theme-adaptive halos. A tied row shows its second dot smaller, inside the first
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

# Difference label beside the second dot of every row: right of it if the value rises, left if it falls
for i in y:
    falls = change[i] < 0
    ax.annotate(
        f"{change[i]:+.1f} h".replace("-", "−"),
        xy=(df[LONGEST][i], i),
        xytext=(-10 if falls else 10, 0),
        textcoords="offset points",
        fontsize=8,
        color=INK_MUTED,
        va="center",
        ha="right" if falls else "left",
    )

# Axes
ax.set_yticks(y, df[LATITUDE])
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
step = 2
x_lo = np.floor(df[[SHORTEST, LONGEST]].min().min() / step) * step
x_hi = np.ceil(df[[SHORTEST, LONGEST]].max().max() / step) * step + step
ax.set_xlim(x_lo, x_hi)
ax.set_xticks(np.arange(x_lo, x_hi + step, step))
ax.set_ylim(len(df) - 0.5, -1.9)

title = "Day Length by Latitude · dumbbell-basic · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK)
ax.set_xlabel(HOURS_LABEL, fontsize=10, color=INK)
ax.set_ylabel(LATITUDE, fontsize=10, color=INK)

# Spines: L-shaped (top + right removed)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Subtle x-axis grid
ax.xaxis.grid(True, color=INK, alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)

leg = ax.legend(fontsize=8, loc="upper left", ncol=2, frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Explicit margins — do NOT use bbox_inches='tight' on savefig (shrinks canvas)
fig.subplots_adjust(left=0.13, right=0.95, top=0.92, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
