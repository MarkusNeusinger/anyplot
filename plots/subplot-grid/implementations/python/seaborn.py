""" anyplot.ai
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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp, marks stops: the scatter points sit on the page, so every step keeps 3:1 against it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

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
    },
)

# Columns: set these to your table's column names
HOUR = "Hours since start"  # role: x
TEMPERATURE = "Temperature (°C)"  # role: y
HUMIDITY = "Relative humidity (%)"  # role: extra
AQI = "Air quality index (AQI)"  # role: extra
PRESSURE = "Pressure (hPa)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("station.csv")
# 48 hourly readings of one environmental monitoring station
np.random.seed(42)
hours = np.arange(48)
temperature = 15 + 8 * np.sin(np.pi * hours / 24) + np.random.normal(0, 0.8, 48)
humidity = 60 + 15 * np.sin(np.pi * (hours - 6) / 24) + np.random.normal(0, 3, 48)
aqi = 40 + 20 * np.abs(np.sin(np.pi * hours / 48)) + np.random.normal(0, 2, 48)
pressure = 1013 + np.cumsum(np.random.normal(0, 0.1, 48))
df = pd.DataFrame({HOUR: hours, TEMPERATURE: temperature, HUMIDITY: humidity, AQI: aqi, PRESSURE: pressure})

# Plot: reads only df and the constants above
# Top row: the two time series over the hours; bottom row: a distribution and a relationship
fig, axes = plt.subplots(2, 2, figsize=(8, 4.5), dpi=400)
ax_temp, ax_air, ax_hist, ax_scatter = axes.flat

# Temperature over time
sns.lineplot(data=df, x=HOUR, y=TEMPERATURE, color=IMPRINT_PALETTE[0], linewidth=2, ax=ax_temp)

# Air quality as bars on the left axis, pressure as a line on its own right axis
sns.barplot(
    data=df, x=HOUR, y=AQI, native_scale=True, color=IMPRINT_PALETTE[2], edgecolor=PAGE_BG, linewidth=0.3, ax=ax_air
)
ax_pressure = ax_air.twinx()
sns.lineplot(
    data=df,
    x=HOUR,
    y=PRESSURE,
    color=IMPRINT_PALETTE[3],
    linewidth=1.6,
    marker="o",
    markersize=3.5,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.4,
    ax=ax_pressure,
)
ax_pressure.set_ylabel(PRESSURE, fontsize=10, color=INK)
ax_pressure.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax_pressure.ticklabel_format(axis="y", useOffset=False)
ax_pressure.spines["top"].set_visible(False)

# Humidity distribution
sns.histplot(data=df, x=HUMIDITY, color=IMPRINT_PALETTE[1], edgecolor=PAGE_BG, linewidth=0.5, alpha=1, ax=ax_hist)

# Temperature against humidity, each point colored by its hour on the Imprint sequential ramp
hour_norm = Normalize(vmin=df[HOUR].min(), vmax=df[HOUR].max())
sns.scatterplot(
    data=df,
    x=TEMPERATURE,
    y=HUMIDITY,
    hue=HOUR,
    palette=imprint_seq,
    hue_norm=hour_norm,
    legend=False,
    s=36,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    ax=ax_scatter,
)
colorbar = fig.colorbar(
    ScalarMappable(norm=hour_norm, cmap=imprint_seq), cax=ax_scatter.inset_axes([1.03, 0.0, 0.035, 1.0])
)
colorbar.set_label(HOUR, fontsize=10, color=INK)
colorbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
colorbar.outline.set_visible(False)

# Style: one title per cell, independent axes each with its own titles; the twin-axis cell's
# title says which mark reads on which axis, so no legend has to cover its bars or its line
cells = [
    (ax_temp, "Temperature over time"),
    (ax_air, "AQI (bars) and pressure (line)"),
    (ax_hist, "Humidity distribution"),
    (ax_scatter, "Temperature against humidity"),
]
for ax, title in cells:
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="medium", color=INK)
    ax.set_xlabel(ax.get_xlabel(), fontsize=10, color=INK)
    ax.set_ylabel(ax.get_ylabel(), fontsize=10, color=INK)
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
    ax.yaxis.grid(True, linewidth=0.5)
    ax.spines[["top", "right"]].set_visible(False)
ax_scatter.xaxis.grid(True, linewidth=0.5)
ax_hist.set_ylabel("Number of readings", fontsize=10, color=INK)

fig.suptitle("subplot-grid · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
