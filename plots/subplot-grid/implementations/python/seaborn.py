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

# Imprint sequential ramp for colored marks (style guide, "Continuous Data")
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
np.random.seed(42)
hours = np.arange(48)
base_temp = 15 + 8 * np.sin(np.pi * hours / 24)
base_humidity = 60 + 15 * np.sin(np.pi * (hours - 6) / 24)
df = pd.DataFrame(
    {
        HOUR: hours,
        TEMPERATURE: base_temp + np.random.normal(0, 0.8, 48),
        HUMIDITY: base_humidity + np.random.normal(0, 3, 48),
        AQI: 40 + 20 * np.abs(np.sin(np.pi * hours / 48)) + np.random.normal(0, 2, 48),
        PRESSURE: 1013 + np.cumsum(np.random.normal(0, 0.1, 48)),
    }
)

# Plot: reads only df and the constants above
fig, axes = plt.subplots(2, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax1, ax2, ax3, ax4 = axes.flat

# Subplot 1: temperature time series (top-left)
sns.lineplot(data=df, x=HOUR, y=TEMPERATURE, ax=ax1, color=IMPRINT_PALETTE[0], linewidth=2)
ax1.set_title("Temperature Over Time", fontsize=10, fontweight="medium")

# Subplot 2: humidity distribution (top-right)
sns.histplot(data=df, x=HUMIDITY, bins=15, ax=ax2, color=IMPRINT_PALETTE[1], alpha=0.7, edgecolor=PAGE_BG)
ax2.set_ylabel("Count")
ax2.set_title("Humidity Distribution", fontsize=10, fontweight="medium")

# Subplot 3: temperature vs humidity, colored by hour (bottom-left)
sns.scatterplot(
    data=df,
    x=TEMPERATURE,
    y=HUMIDITY,
    hue=HOUR,
    palette=imprint_seq,
    s=28,
    alpha=0.9,
    ax=ax3,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    legend=False,
)
ax3.set_title("Temperature vs Humidity", fontsize=10, fontweight="medium")
cbar = fig.colorbar(
    ScalarMappable(norm=Normalize(df[HOUR].min(), df[HOUR].max()), cmap=imprint_seq), ax=ax3, pad=0.02, fraction=0.05
)
cbar.set_label(HOUR, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Subplot 4: AQI bars with pressure line on a twin axis (bottom-right)
ax4_twin = ax4.twinx()
ax4.bar(df[HOUR], df[AQI], alpha=0.6, color=IMPRINT_PALETTE[2], label=AQI, width=0.8, edgecolor=PAGE_BG, linewidth=0.3)
ax4_twin.plot(
    df[HOUR], df[PRESSURE], color=IMPRINT_PALETTE[3], linewidth=1.8, marker="o", markersize=2.5, label="Pressure"
)
ax4.set_title("Air Quality & Pressure", fontsize=10, fontweight="medium")
ax4.set_ylabel(AQI)
ax4_twin.set_ylabel(PRESSURE)
ax4.set_xlabel(HOUR)
# Headroom above the marks keeps the legend clear of bars and line
ax4.set_ylim(0, df[AQI].max() * 1.35)
p_lo, p_hi = df[PRESSURE].min(), df[PRESSURE].max()
ax4_twin.set_ylim(p_lo - 0.25 * (p_hi - p_lo), p_hi + 0.7 * (p_hi - p_lo))
handles1, labels1 = ax4.get_legend_handles_labels()
handles2, labels2 = ax4_twin.get_legend_handles_labels()
ax4.legend(handles1 + handles2, labels1 + labels2, fontsize=7, loc="upper center", ncol=2)

# Style shared by all cells
for ax in (ax1, ax2, ax3, ax4):
    ax.tick_params(axis="both", labelsize=7, colors=INK_SOFT)
    ax.xaxis.label.set_size(8)
    ax.yaxis.label.set_size(8)
    ax.spines["top"].set_visible(False)
    ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)
    if ax is not ax4:
        ax.spines["right"].set_visible(False)
ax4_twin.spines["top"].set_visible(False)
ax4_twin.tick_params(axis="y", labelsize=7, colors=INK_SOFT)
ax4_twin.yaxis.label.set_size(8)
ax4_twin.spines["right"].set_color(INK_SOFT)

fig.suptitle("subplot-grid · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
