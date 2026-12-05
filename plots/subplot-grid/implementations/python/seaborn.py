"""anyplot.ai
subplot-grid: Subplot Grid Layout
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored marks (theme-specific stops)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Apply theme to seaborn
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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
HOUR = "Hours since start"  # role: x
TEMPERATURE = "Temperature (°C)"  # role: y
HUMIDITY = "Humidity (%)"  # role: extra
AQI = "AQI"  # role: extra
PRESSURE = "Pressure (hPa)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("station.csv")
# Environmental monitoring station: 48 hourly readings
np.random.seed(42)
hours = np.arange(48)
df = pd.DataFrame(
    {
        HOUR: hours,
        TEMPERATURE: 15 + 8 * np.sin(np.pi * hours / 24) + np.random.normal(0, 0.8, 48),
        HUMIDITY: 60 + 15 * np.sin(np.pi * (hours - 6) / 24) + np.random.normal(0, 3, 48),
        AQI: 40 + 20 * np.abs(np.sin(np.pi * hours / 48)) + np.random.normal(0, 2, 48),
        PRESSURE: 1013 + np.cumsum(np.random.normal(0, 0.1, 48)),
    }
)

# Plot: reads only df and the constants above
fig, axes = plt.subplots(2, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax1, ax2, ax3, ax4 = axes.ravel()

# Subplot 1: temperature time series (top-left)
sns.lineplot(data=df, x=HOUR, y=TEMPERATURE, ax=ax1, color=IMPRINT_PALETTE[0], linewidth=1.8)
ax1.set_title("Temperature Over Time")

# Subplot 2: humidity distribution (top-right)
sns.histplot(data=df, x=HUMIDITY, bins=15, ax=ax2, color=IMPRINT_PALETTE[1], alpha=0.8, edgecolor=PAGE_BG)
ax2.set_ylabel("Frequency")
ax2.set_title("Humidity Distribution")

# Subplot 3: temperature vs humidity, colored by hour (bottom-left)
sns.scatterplot(
    data=df,
    x=TEMPERATURE,
    y=HUMIDITY,
    hue=HOUR,
    palette=imprint_seq,
    s=40,
    alpha=0.9,
    ax=ax3,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    legend=False,
)
ax3.set_title("Temperature vs Humidity")
# Color bar drawn in an inset beside the cell so the plot area keeps its width
cax = ax3.inset_axes([1.03, 0.0, 0.035, 1.0])
cbar = fig.colorbar(ScalarMappable(Normalize(df[HOUR].min(), df[HOUR].max()), imprint_seq), cax=cax)
cbar.set_label(HOUR, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Subplot 4: AQI bars with pressure line on a twin axis (bottom-right)
ax4_twin = ax4.twinx()
ax4.bar(df[HOUR], df[AQI], color=IMPRINT_PALETTE[2], alpha=0.9, label=AQI, width=0.8, edgecolor=PAGE_BG, linewidth=0.3)
ax4_twin.plot(
    df[HOUR], df[PRESSURE], color=IMPRINT_PALETTE[3], linewidth=1.8, marker="o", markersize=2.5, label="Pressure"
)
ax4.set_title("Air Quality & Pressure")
ax4.set_ylabel(AQI)
ax4_twin.set_ylabel(PRESSURE)
# Headroom above the data keeps the legend off the marks
ax4.set_ylim(0, df[AQI].max() * 1.35)
p_lo, p_hi = df[PRESSURE].min(), df[PRESSURE].max()
ax4_twin.set_ylim(p_lo - 0.05 * (p_hi - p_lo), p_hi + 0.55 * (p_hi - p_lo))
handles1, labels1 = ax4.get_legend_handles_labels()
handles2, labels2 = ax4_twin.get_legend_handles_labels()
ax4.legend(handles1 + handles2, labels1 + labels2, fontsize=7, loc="upper center", ncol=2)

# Style shared across the grid
for ax in (ax1, ax2, ax3, ax4):
    ax.set_title(ax.get_title(), fontsize=11, fontweight="medium", color=INK)
    ax.set_xlabel(ax.get_xlabel(), fontsize=9, color=INK)
    ax.set_ylabel(ax.get_ylabel(), fontsize=9, color=INK)
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
    ax.spines["top"].set_visible(False)
    ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)
ax4_twin.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax4_twin.set_ylabel(PRESSURE, fontsize=9, color=INK)
ax4_twin.spines["top"].set_visible(False)
for ax in (ax1, ax2, ax3):
    ax.spines["right"].set_visible(False)

fig.suptitle("subplot-grid · python · seaborn · anyplot.ai", fontsize=14, fontweight="medium", color=INK)
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
