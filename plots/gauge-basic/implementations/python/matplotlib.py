""" anyplot.ai
gauge-basic: Basic Gauge Chart
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-26
"""

import os
import sys


# Script named matplotlib.py shadows the installed package when run from its own directory.
# Removing the first sys.path entry (the script's directory) before any matplotlib import
# restores the normal package lookup — the venv site-packages takes over.
sys.path.pop(0)

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Imprint semantic anchors: green = where the reading should be, amber = caution, red = farthest from it
GOOD, WARN, BAD = IMPRINT_PALETTE[0], "#DDCC77", IMPRINT_PALETTE[4]
# Zone name ink: light on red, dark on amber and green, in both themes
ZONE_LABEL_COLORS = {GOOD: "#1A1A17", WARN: "#1A1A17", BAD: "#F0EFE8"}
ANGLE_RANGE = 180  # semi-circular dial, left = minimum, right = maximum

# Columns: set these to your table's column names
VALUE = "Tire Pressure (bar)"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Limit 1", "Limit 2", "Limit 3", "Limit 4"]  # role: threshold_
RECOMMENDED = "Recommended (bar)"  # role: extra
ZONE_1 = "Zone 1"  # role: extra
ZONE_2 = "Zone 2"  # role: extra
ZONE_3 = "Zone 3"  # role: extra
ZONE_4 = "Zone 4"  # role: extra
ZONE_5 = "Zone 5"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("kpi.csv")
# Car tire pressure: monitors warn 20 % below the recommended 2.5 bar, i.e. at 2.0 bar
df = pd.DataFrame(
    {
        VALUE: [1.8],
        MIN_VALUE: [1.5],
        MAX_VALUE: [3.5],
        THRESHOLDS[0]: [2.0],
        THRESHOLDS[1]: [2.3],
        THRESHOLDS[2]: [2.7],
        THRESHOLDS[3]: [3.0],
        RECOMMENDED: [2.5],
        ZONE_1: ["Too low"],
        ZONE_2: ["Low"],
        ZONE_3: ["Good"],
        ZONE_4: ["High"],
        ZONE_5: ["Too high"],
    }
)

# Plot: reads only df and the constants above
row = df.iloc[0]
ZONES = [ZONE_1, ZONE_2, ZONE_3, ZONE_4, ZONE_5]
value = pd.to_numeric(row.get(VALUE), errors="coerce")
recommended = pd.to_numeric(row.get(RECOMMENDED), errors="coerce")
limits = np.unique(pd.to_numeric(row.reindex(THRESHOLDS), errors="coerce").dropna().to_numpy())

# A missing scale end is taken from the numbers that are there
known = np.concatenate([limits, [v for v in (value, recommended) if pd.notna(v)]])
min_value = pd.to_numeric(row.get(MIN_VALUE), errors="coerce")
max_value = pd.to_numeric(row.get(MAX_VALUE), errors="coerce")
if pd.isna(min_value):
    min_value = known.min() - 0.1 * np.ptp(known) if known.size > 1 else (known[0] - 1 if known.size else 0.0)
if pd.isna(max_value):
    max_value = known.max() + 0.1 * np.ptp(known) if known.size > 1 else (known[0] + 1 if known.size else 1.0)
span = max_value - min_value
limits = limits[(limits > min_value) & (limits < max_value)]


def angle_of(x):
    """Dial angle in degrees: minimum at 180 (left), maximum at 0 (right)."""
    return ANGLE_RANGE - (x - min_value) / span * ANGLE_RANGE


# Zone colors: the zone holding the recommended value is green, the farthest zone red, amber between
zone_bounds = [min_value, *limits, max_value]
n_zones = len(zone_bounds) - 1
if limits.size and pd.notna(recommended):
    good_zone = int(np.searchsorted(limits, recommended, side="right"))
elif limits.size:
    good_zone = n_zones // 2
else:
    good_zone = 0
reach = max(good_zone, n_zones - 1 - good_zone)
zone_colors = [GOOD if i == good_zone else BAD if abs(i - good_zone) == reach else WARN for i in range(n_zones)]
zone_names = [row.get(ZONES[i]) if i < len(ZONES) else None for i in range(n_zones)]

# Landscape canvas (3200×1800): the half circle fills its width
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

BAND_INNER = 0.62
for i in range(n_zones):
    wedge = mpatches.Wedge(
        center=(0, 0),
        r=1.0,
        theta1=angle_of(zone_bounds[i + 1]),
        theta2=angle_of(zone_bounds[i]),
        width=1.0 - BAND_INNER,
        # Without limits the dial is one neutral track
        facecolor=zone_colors[i] if limits.size else INK_MUTED,
        edgecolor=PAGE_BG,
        linewidth=2,
    )
    ax.add_patch(wedge)

    # Zone name at the arc midpoint, along the arc
    if limits.size and isinstance(zone_names[i], str):
        mid_angle = angle_of((zone_bounds[i] + zone_bounds[i + 1]) / 2)
        mid_rad = np.radians(mid_angle)
        ax.text(
            0.895 * np.cos(mid_rad),
            0.895 * np.sin(mid_rad),
            zone_names[i],
            ha="center",
            va="center",
            fontsize=11,
            fontweight="bold",
            color=ZONE_LABEL_COLORS[zone_colors[i]],
            rotation=mid_angle - 90,
            rotation_mode="anchor",
        )

# Numbers only at the two ends and at the limits
for tick in [min_value, *limits, max_value]:
    tick_rad = np.radians(angle_of(tick))
    cos, sin = np.cos(tick_rad), np.sin(tick_rad)
    ax.plot([1.02 * cos, 1.08 * cos], [1.02 * sin, 1.08 * sin], color=INK, linewidth=2.5, solid_capstyle="butt")
    ax.text(
        1.11 * cos,
        1.11 * sin,
        f"{tick:.1f}",
        ha="right" if cos < -0.3 else "left" if cos > 0.3 else "center",
        va="center" if abs(cos) > 0.9 else "bottom",
        fontsize=14,
        fontweight="bold",
        color=INK_SOFT,
    )

# Needle: a tapered pointer with a page-colored edge, ending in the band below the zone names;
# it stops at the end of the scale when the value lies beyond it
if pd.notna(value):
    needle_rad = np.radians(angle_of(np.clip(value, min_value, max_value)))
    direction = np.array([np.cos(needle_rad), np.sin(needle_rad)])
    side = np.array([-direction[1], direction[0]])
    tip = 0.80 * direction
    ax.add_patch(
        mpatches.Polygon(
            [tip, 0.035 * side, -0.035 * side],
            closed=True,
            facecolor=INK,
            edgecolor=PAGE_BG,
            linewidth=1.5,
            joinstyle="round",
            zorder=9,
        )
    )

# Center cap (two-tone for definition)
ax.add_patch(plt.Circle((0, 0), 0.075, facecolor=INK, edgecolor=PAGE_BG, linewidth=1.5, zorder=10))
ax.add_patch(plt.Circle((0, 0), 0.028, facecolor=PAGE_BG, edgecolor="none", zorder=11))

# Value in the text color, with the measure's name and unit beneath it
ax.text(
    0,
    -0.29,
    f"{value:g}" if pd.notna(value) else "–",
    ha="center",
    va="center",
    fontsize=48,
    fontweight="bold",
    color=INK,
)
ax.text(0, -0.5, VALUE, ha="center", va="center", fontsize=16, color=INK_MUTED)

# Title
title = "gauge-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=4)

# Frame: the data limits follow the axes' own aspect, so the half circle fills the canvas
ax.set_aspect("equal")
ax.set_xlim(-1.67, 1.67)
ax.set_ylim(-0.62, 1.26)
ax.axis("off")

fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.01)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
