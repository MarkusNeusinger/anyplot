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

# Zone colors — semantic mapping per spec (conventional fitness zone colors)
# Z1 grey   → Imprint muted anchor (theme-adaptive)
# Z2 blue   → Imprint #4467A3
# Z3 green  → Imprint #009E73 (brand green; aerobic / moderate effort)
# Z4 orange → Imprint #BD8233 (ochre, nearest to orange in Imprint palette)
# Z5 red    → Imprint #AE3030 (matte red, semantic anchor for max / critical)
# Extra entries keep the list long enough for any number of zones
ZONE_COLORS = [INK_MUTED, "#4467A3", "#009E73", "#BD8233", "#AE3030", "#C475FD", "#2ABCCD", "#954477"]

# Columns
ZONE = "zone"  # role: zone
MINUTES = "minutes"  # role: minutes

# Data — 60-minute tempo run: most time near threshold (Z4)
# Each zone label carries zone id / zone name / HR boundary, one line each
df = pd.DataFrame(
    {
        ZONE: [
            "Z1\nRecovery\n< 111 bpm",
            "Z2\nEndurance\n111–130 bpm",
            "Z3\nAerobic\n130–148 bpm",
            "Z4\nThreshold\n148–166 bpm",
            "Z5\nMaximum\n> 166 bpm",
        ],
        MINUTES: [5, 10, 18, 20, 7],
    }
)

# Plot — landscape 3200 × 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Zones keep their row order (Z1 → Z5); saturation=1 keeps the exact Imprint hexes
sns.barplot(
    data=df,
    x=ZONE,
    y=MINUTES,
    hue=ZONE,
    palette=ZONE_COLORS[: df[ZONE].nunique()],
    saturation=1,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    width=0.55,
    errorbar=None,
    legend=False,
    ax=ax,
)

# Duration label above each bar (one container per hue level)
for container in ax.containers:
    ax.bar_label(container, fmt="%g min", padding=4, fontsize=9, fontweight="bold", color=INK)

# X-tick labels: the zone column holds id / name / HR boundary
ax.tick_params(axis="x", labelsize=8)
ax.tick_params(axis="x", which="both", length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

# Title and axis labels
title = "bar-heart-rate-zones · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel("Heart Rate Zone", fontsize=10, color=INK, labelpad=10)
ax.set_ylabel("Time (minutes)", fontsize=10, color=INK, labelpad=8)

# Y-axis grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Spines
sns.despine(ax=ax, top=True, right=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Y-axis range — headroom for bar labels
ax.set_ylim(0, df[MINUTES].max() * 1.3)

# Layout
fig.subplots_adjust(left=0.09, right=0.97, top=0.93, bottom=0.22)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
