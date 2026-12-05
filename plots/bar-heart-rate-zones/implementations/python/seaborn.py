""" anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-05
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
# Conventional zone colors in Z1 -> Z5 order, on Imprint hexes (semantic exception):
# grey = theme-adaptive muted anchor, blue, green, ochre (nearest to orange), red
ZONE_COLORS = [INK_MUTED, "#4467A3", "#009E73", "#BD8233", "#AE3030"]

# Columns: set these to your table's column names
ZONE = "Heart rate zone"  # role: zone
MINUTES = "Time (minutes)"  # role: minutes
ZONE_NAME = "Zone name"  # role: extra
HR_RANGE = "Heart rate range"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("zones.csv")
# 60-minute tempo run: most time near threshold (Z4)
df = pd.DataFrame(
    {
        ZONE: ["Z1", "Z2", "Z3", "Z4", "Z5"],
        ZONE_NAME: ["Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"],
        MINUTES: [5, 10, 18, 20, 7],
        HR_RANGE: ["< 111 bpm", "111–130 bpm", "130–148 bpm", "148–166 bpm", "> 166 bpm"],
    }
)

# Plot
n_zones = df[ZONE].nunique()
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

sns.barplot(
    data=df,
    x=ZONE,
    y=MINUTES,
    hue=ZONE,
    palette=ZONE_COLORS[:n_zones],
    saturation=1,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    width=0.55,
    errorbar=None,
    legend=False,
    ax=ax,
)

# Duration labels above each bar
for container in ax.containers:
    ax.bar_label(container, fmt="%g min", padding=4, fontsize=9, fontweight="bold", color=INK)

# Three-line x ticks: zone id / zone name / heart rate range
ax.set_xticks(range(len(df)))
ax.set_xticklabels(df[ZONE] + "\n" + df[ZONE_NAME] + "\n" + df[HR_RANGE], fontsize=8)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", labelsize=8)

ax.set_title("bar-heart-rate-zones · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=12)
ax.set_xlabel(ZONE, fontsize=10, labelpad=10)
ax.set_ylabel(MINUTES, fontsize=10, labelpad=8)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)
sns.despine(ax=ax)
ax.set_ylim(0, df[MINUTES].max() * 1.3)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
