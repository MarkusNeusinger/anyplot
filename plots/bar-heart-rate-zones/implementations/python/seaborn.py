"""anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Seaborn theme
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
# Conventional fitness zone colors (semantic exception), nearest Imprint hues:
# Z1 grey (muted anchor), Z2 blue, Z3 green, Z4 orange -> ochre, Z5 red
ZONE_COLORS = {"Z1": INK_MUTED, "Z2": "#4467A3", "Z3": "#009E73", "Z4": "#BD8233", "Z5": "#AE3030"}

# Columns: set these to your table's column names
ZONE = "Heart Rate Zone"  # role: zone
MINUTES = "Time (minutes)"  # role: minutes
HR_LOW = "HR low (bpm)"  # role: hr_low
HR_HIGH = "HR high (bpm)"  # role: hr_high
ZONE_NAME = "Zone name"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("zones.csv")
# 60-minute tempo run: most time near threshold (Z4); Z1 has no lower and Z5 no upper bound
df = pd.DataFrame(
    {
        ZONE: ["Z1", "Z2", "Z3", "Z4", "Z5"],
        ZONE_NAME: ["Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"],
        MINUTES: [5, 10, 18, 20, 7],
        HR_LOW: [np.nan, 111, 130, 148, 166],
        HR_HIGH: [111, 130, 148, 166, np.nan],
    }
)

# Plot: reads only df and the constants above
zone_palette = {
    z: ZONE_COLORS.get(z, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, z in enumerate(df[ZONE].unique())
}


def hr_text(low, high):
    if pd.isna(low):
        return f"< {high:.0f} bpm"
    if pd.isna(high):
        return f"> {low:.0f} bpm"
    return f"{low:.0f}–{high:.0f} bpm"


# Multi-line x-tick labels: zone ID / zone name / HR boundary
x_tick_labels = [
    f"{z}\n{n}\n{hr_text(lo, hi)}"
    for z, n, lo, hi in zip(df[ZONE], df[ZONE_NAME], df[HR_LOW], df[HR_HIGH], strict=True)
]
top = df[MINUTES].max()

# Landscape 3200 x 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.barplot(
    data=df,
    x=ZONE,
    y=MINUTES,
    hue=ZONE,
    palette=zone_palette,
    ax=ax,
    errorbar=None,
    legend=False,
    width=0.55,
    edgecolor=PAGE_BG,
    linewidth=1.2,
)

# X-tick labels (zone ID / name / HR boundary)
ax.set_xticks(range(len(df)))
ax.set_xticklabels(x_tick_labels, fontsize=8)
ax.tick_params(axis="x", which="both", length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

# Bar duration labels
for patch in ax.patches:
    mins = patch.get_height()
    ax.text(
        patch.get_x() + patch.get_width() / 2,
        patch.get_height() + top * 0.02,
        f"{mins:g} min",
        ha="center",
        va="bottom",
        fontsize=9,
        fontweight="bold",
        color=INK,
    )

# Style
ax.set_title("bar-heart-rate-zones · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=12)
ax.set_xlabel(ZONE, fontsize=10, labelpad=10)
ax.set_ylabel(MINUTES, fontsize=10, labelpad=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)
sns.despine(ax=ax, top=True, right=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.set_ylim(0, top * 1.3)  # headroom for bar labels
fig.subplots_adjust(left=0.09, right=0.97, top=0.93, bottom=0.22)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
