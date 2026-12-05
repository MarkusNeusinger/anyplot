"""anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: canonical order, first series always #009E73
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
# Conventional fitness zone colors (semantic exception), mapped to the nearest Imprint hues:
# Z1 grey (theme-adaptive muted anchor), Z2 blue, Z3 green, Z4 orange (ochre), Z5 red
ZONE_COLORS = {"Z1": INK_MUTED, "Z2": "#4467A3", "Z3": "#009E73", "Z4": "#BD8233", "Z5": "#AE3030"}

# Columns: set these to your table's column names
ZONE = "Zone"  # role: zone
ZONE_NAME = "Zone name"  # role: extra
HR_RANGE = "Heart rate range"  # role: extra
MINUTES = "Time (minutes)"  # role: minutes

# Data: 60-minute tempo run, most time near threshold (Z4); replace with your own table,
# for example df = pd.read_csv("zones.csv")
df = pd.DataFrame(
    {
        ZONE: ["Z1", "Z2", "Z3", "Z4", "Z5"],
        ZONE_NAME: ["Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"],
        HR_RANGE: ["< 111 bpm", "111–130 bpm", "130–148 bpm", "148–166 bpm", "> 166 bpm"],
        MINUTES: [5, 10, 18, 20, 7],
    }
)

# Plot
# Colors looked up per zone, falling back to the palette by position
zone_palette = {z: ZONE_COLORS.get(z, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, z in enumerate(df[ZONE])}
# Multi-line x-tick labels: zone ID / zone name / HR boundary
x_tick_labels = [f"{z}\n{n}\n{h}" for z, n, h in zip(df[ZONE], df[ZONE_NAME], df[HR_RANGE], strict=True)]

# Landscape 3200 × 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# One bar per zone in data order (Z1 to Z5), page-colored edges cut the gridlines cleanly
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

# Duration label above each bar
for container in ax.containers:
    ax.bar_label(container, fmt="%g min", padding=4, fontsize=9, fontweight="bold", color=INK)

# Ticks
ax.set_xticks(range(len(df)), x_tick_labels, fontsize=8)
ax.tick_params(axis="x", which="both", length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

# Title and axis labels
title = "bar-heart-rate-zones · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel("Heart Rate Zone", fontsize=10, color=INK, labelpad=10)
ax.set_ylabel(MINUTES, fontsize=10, color=INK, labelpad=8)

# Y-axis grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Spines
sns.despine(ax=ax, top=True, right=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Y-axis range: zero baseline, headroom for bar labels
ax.set_ylim(0, df[MINUTES].max() * 1.3)

# Layout
fig.subplots_adjust(left=0.09, right=0.97, top=0.89, bottom=0.19)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
