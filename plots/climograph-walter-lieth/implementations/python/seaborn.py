""" anyplot.ai
climograph-walter-lieth: Walter-Lieth Climate Diagram
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-30
"""

import os
import sys


# Prevent the script directory from shadowing the seaborn package on sys.path
_this_dir = os.path.abspath(os.path.dirname(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir]

import matplotlib.lines as mlines
import matplotlib.patches as mpatches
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

# Imprint palette — semantic assignments
# Temperature → matte red (Imprint slot 5, semantic: heat)
# Precipitation → blue (Imprint slot 3, semantic: water/sky)
TEMP_COLOR = "#AE3030"
PRECIP_COLOR = "#4467A3"
# Frost months: Imprint cyan (slot 6), clearly apart from the humid blue
FROST_COLOR = "#2ABCCD"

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
# Walter-Lieth dual-scale: 10°C = 20 mm below 100 mm (2:1); above 100 mm compressed 10:1
PERHUMID_THRESHOLD = 100.0
PERHUMID_Y = PERHUMID_THRESHOLD / 2.0  # = 50.0 on the temperature axis
MM_TICKS = np.array([0.0, 20.0, 40.0, 60.0, 100.0, 200.0])  # conventional right-axis ticks

# Columns: set these to your table's column names
MONTH = "Month"  # role: month
TEMPERATURE = "Temperature (°C)"  # role: temperature
PRECIP = "Precipitation (mm)"  # role: precipitation
STATION = "Station"  # role: station_name
ELEVATION = "Elevation (m)"  # role: elevation

# Data: replace this block with your own table, for example df = pd.read_csv("climate_normals.csv")
# Fictional Pyrenean highland station: frost months (Jan/Feb/Dec), summer arid period, perhumid October
df = pd.DataFrame(
    {
        MONTH: ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"],
        TEMPERATURE: [-4.0, -2.0, 4.0, 10.0, 15.0, 22.0, 27.0, 26.0, 20.0, 12.0, 4.0, -2.0],
        PRECIP: [30, 25, 55, 75, 65, 20, 8, 12, 85, 120, 90, 40],
        STATION: "Serra Alta Station (1991–2020)",
        ELEVATION: 1240,
    }
)

# Plot
temp = df[TEMPERATURE].to_numpy(dtype=float)
precip = df[PRECIP].to_numpy(dtype=float)
T_MEAN = round(np.nanmean(temp), 1)
P_TOTAL = int(np.nansum(precip))


def to_scale(mm):
    """Precipitation in mm to its position on the temperature axis."""
    return np.where(mm <= PERHUMID_THRESHOLD, mm / 2.0, PERHUMID_Y + (mm - PERHUMID_THRESHOLD) / 10.0)


precip_t = to_scale(precip)
tick_pos = to_scale(MM_TICKS)
x = np.arange(len(df))
df["Month position"] = x
df["Precipitation, temperature scale"] = precip_t

Y_MIN = min(np.nanmin(temp), 0) - 6
Y_MAX = max(np.nanmax(temp), np.nanmax(precip_t), tick_pos.max()) + 3  # shared by both axes

# Figure (landscape 3200×1800)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Theme-adaptive fill alphas: arid fill is nearly invisible on dark near-black surface
ARID_ALPHA = 0.45 if THEME == "dark" else 0.22
HUMID_ALPHA = 0.40 if THEME == "dark" else 0.26
FROST_ALPHA = 0.55

# Humid fill (blue): where precip_t >= temperature, capped at perhumid threshold
ax.fill_between(
    x,
    temp,
    np.minimum(precip_t, PERHUMID_Y),
    where=precip_t >= temp,
    color=PRECIP_COLOR,
    alpha=HUMID_ALPHA,
    interpolate=True,
    zorder=1,
)

# Perhumid fill (solid blue): P > 100 mm — solid to mark "very wet" zone above 100 mm
perhumid_mask = precip > PERHUMID_THRESHOLD
ax.fill_between(
    x, PERHUMID_Y, precip_t, where=perhumid_mask, color=PRECIP_COLOR, alpha=0.90, interpolate=True, zorder=1
)

# Arid fill (red): where temperature exceeds precipitation curve
ax.fill_between(
    x, temp, precip_t, where=temp >= precip_t, color=TEMP_COLOR, alpha=ARID_ALPHA, interpolate=True, zorder=1
)

# Frost month indicators: solid blue bar from Y_MIN to 0 for months with mean T < 0°C
frost = temp < 0
ax.bar(x[frost], 0 - Y_MIN, bottom=Y_MIN, width=0.9, color=FROST_COLOR, alpha=FROST_ALPHA, edgecolor="none", zorder=2)

# Temperature and precipitation lines via seaborn
sns.lineplot(data=df, x="Month position", y=TEMPERATURE, ax=ax, color=TEMP_COLOR, linewidth=2.5, zorder=3)
sns.lineplot(
    data=df,
    x="Month position",
    y="Precipitation, temperature scale",
    ax=ax,
    color=PRECIP_COLOR,
    linewidth=2.5,
    zorder=3,
)

# Perhumid threshold line — marks scale change at 100 mm
ax.axhline(PERHUMID_Y, color=PRECIP_COLOR, linewidth=0.9, linestyle="--", alpha=0.55, zorder=2)

# Zero-degree reference line
ax.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.5, zorder=1)

# Left (temperature) axis styling
ax.set_ylim(Y_MIN, Y_MAX)
ax.set_xlim(-0.5, len(df) - 0.5)
ax.set_xlabel("")
ax.set_xticks(x)
ax.set_xticklabels(df[MONTH], fontsize=8)
ax.set_yticks(np.arange(0, np.ceil(np.nanmax(temp) / 10) * 10 + 1, 10))
ax.tick_params(axis="y", colors=TEMP_COLOR, labelsize=8)
ax.set_ylabel(TEMPERATURE, fontsize=10, color=TEMP_COLOR, labelpad=6)
ax.spines["left"].set_color(TEMP_COLOR)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK, zorder=0)

# Remove top and right spines — seaborn-idiomatic
sns.despine(ax=ax, right=True, top=True)

# Right precipitation axis with dual-scale tick labels (0, 20, 40, 60, 100, 200 mm)
ax2 = ax.twinx()
ax2.set_yticks(tick_pos)
ax2.set_yticklabels([str(int(p)) for p in MM_TICKS])
ax2.set_ylim(Y_MIN, Y_MAX)
ax2.tick_params(axis="y", labelsize=8, colors=PRECIP_COLOR)
ax2.set_ylabel(PRECIP, fontsize=10, color=PRECIP_COLOR, labelpad=8)
ax2.spines["right"].set_color(PRECIP_COLOR)
ax2.spines["top"].set_visible(False)
ax2.spines["bottom"].set_visible(False)
ax2.spines["left"].set_visible(False)

# Legend with proxy artists
leg = ax.legend(
    handles=[
        mlines.Line2D([], [], color=TEMP_COLOR, linewidth=2.5, label="Temperature"),
        mlines.Line2D([], [], color=PRECIP_COLOR, linewidth=2.5, label="Precipitation"),
        mpatches.Patch(facecolor=PRECIP_COLOR, alpha=HUMID_ALPHA, label="Humid period"),
        mpatches.Patch(facecolor=PRECIP_COLOR, alpha=0.90, label="Perhumid >100 mm"),
        mpatches.Patch(facecolor=TEMP_COLOR, alpha=ARID_ALPHA, label="Arid period"),
        mpatches.Patch(facecolor=FROST_COLOR, alpha=FROST_ALPHA, label="Frost month (mean T < 0 °C)"),
    ],
    fontsize=8,
    ncol=2,
    loc="upper left",
    bbox_to_anchor=(0.01, 0.89),
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    framealpha=0.9,
)
for text in leg.get_texts():
    text.set_color(INK)

# Station header
header = f"{df[STATION].iloc[0]}  ·  {df[ELEVATION].iloc[0]} m    T = {T_MEAN} °C  ·  P = {P_TOTAL} mm"
ax.text(
    0.5,
    0.97,
    header,
    transform=ax.transAxes,
    ha="center",
    va="top",
    fontsize=8.5,
    color=INK,
    bbox={"boxstyle": "round,pad=0.35", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
)

# Title
title = "climograph-walter-lieth · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=10)

# Layout and save
fig.subplots_adjust(left=0.09, right=0.88, bottom=0.09, top=0.84)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
