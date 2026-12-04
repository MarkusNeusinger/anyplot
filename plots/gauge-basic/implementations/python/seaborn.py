"""anyplot.ai
gauge-basic: Basic Gauge Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# matplotlib.py in this directory is a sibling implementation — remove own dir from sys.path
# so it does not shadow the installed matplotlib package
_own_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != _own_dir]

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_hex


# Imprint palette chrome — theme-adaptive
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint semantic anchors for CPU health zones (low usage = good, high = danger)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ZONE_NORMAL = IMPRINT_PALETTE[0]  # Imprint green — healthy CPU load
ZONE_MODERATE = "#DDCC77"  # Imprint amber — elevated load, caution
ZONE_HIGH = "#AE3030"  # Imprint red — high CPU, intervention needed

# Constants
ZONE_LABELS = ["Normal", "Moderate", "High"]  # good -> bad, matching the three semantic anchors

# Columns: set these to your table's column names
VALUE = "Value"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2"]  # role: threshold_
METRIC = "Metric"  # role: extra
ZONES = "Zone"  # name of the zone column built below the Data block

# Data: replace this block with your own table, for example df = pd.read_csv("gauge.csv")
# One row: the value, the scale ends, one column per zone boundary and the metric name.
df = pd.DataFrame(
    {
        VALUE: [83],
        MIN_VALUE: [0],
        MAX_VALUE: [100],
        THRESHOLDS[0]: [40],
        THRESHOLDS[1]: [80],
        METRIC: ["CPU Utilization"],
    }
)

# Plot
value = df[VALUE].iloc[0]
min_value = df[MIN_VALUE].iloc[0]
max_value = df[MAX_VALUE].iloc[0]
metric = df[METRIC].iloc[0]
thresholds = [df[col].iloc[0] for col in THRESHOLDS]
zone_names = ZONE_LABELS[: len(thresholds) + 1]

# Gauge geometry (unit-square axis coordinates)
center = (0.5, 0.42)
radius = 0.38
width = 0.15
start_angle = 180
end_angle = 0
angle_range = start_angle - end_angle
value_range = max_value - min_value

zone_boundaries = [min_value, *thresholds, max_value]
n_zones = len(zone_boundaries) - 1
# Good -> caution -> bad: the three semantic anchors, one step per zone (exact for three zones)
zone_colors = LinearSegmentedColormap.from_list("zones", [ZONE_NORMAL, ZONE_MODERATE, ZONE_HIGH])(
    np.linspace(0, 1, n_zones)
)

# Seaborn theme with Imprint chrome — applies globally to all axes
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK_MUTED,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)


# Arc zones: one sns.lineplot call draws the three bands as thick butt-capped lines, one hue per zone
def arc_points(v_from, v_to, n=120):
    """Points on the dial centreline between two values of the scale."""
    ang = np.radians(start_angle - (np.linspace(v_from, v_to, n) - min_value) / value_range * angle_range)
    return center[0] + radius * np.cos(ang), center[1] + radius * np.sin(ang)


arc = pd.concat(
    [
        pd.DataFrame({"x": arc_points(lo, hi)[0], "y": arc_points(lo, hi)[1], ZONES: name})
        for lo, hi, name in zip(zone_boundaries[:-1], zone_boundaries[1:], zone_names, strict=True)
    ]
)
zone_palette = dict(zip(zone_names, [to_hex(c) for c in zone_colors], strict=True))
ring_pt = 0.15 * 6 * 72 * 0.87  # ring thickness: axes units -> points on the 6 in canvas
sns.lineplot(
    data=arc,
    x="x",
    y="y",
    hue=ZONES,
    palette=zone_palette,
    sort=False,
    estimator=None,
    legend=False,
    linewidth=ring_pt,
    solid_capstyle="butt",
    ax=ax,
    zorder=2,
)

# Zone boundary dividers and needle: short line segments through sns.lineplot, one unit per segment
segments = []
for threshold in thresholds:
    rad = np.radians(start_angle - (threshold - min_value) / value_range * angle_range)
    for r in (radius - width / 2, radius + width / 2):
        segments.append((f"divider {threshold}", center[0] + r * np.cos(rad), center[1] + r * np.sin(rad)))
needle_angle = start_angle - (value - min_value) / value_range * angle_range
needle_rad = np.radians(needle_angle)
needle_length = radius + width / 2 - 0.012
segments += [
    ("needle", center[0], center[1]),
    ("needle", center[0] + needle_length * np.cos(needle_rad), center[1] + needle_length * np.sin(needle_rad)),
]
lines = pd.DataFrame(segments, columns=["segment", "x", "y"])
dividers = lines[lines["segment"] != "needle"]
sns.lineplot(
    data=dividers,
    x="x",
    y="y",
    units="segment",
    estimator=None,
    sort=False,
    color=INK_SOFT,
    linewidth=2,
    solid_capstyle="butt",
    legend=False,
    ax=ax,
    zorder=3,
)
sns.lineplot(
    data=lines[lines["segment"] == "needle"],
    x="x",
    y="y",
    estimator=None,
    sort=False,
    color=INK,
    linewidth=3,
    solid_capstyle="round",
    ax=ax,
    zorder=12,
)

# Hub: page-colored ring plus ink disc, two sns.scatterplot layers
hub = pd.DataFrame({"x": [center[0]], "y": [center[1]]})
sns.scatterplot(data=hub, x="x", y="y", color=PAGE_BG, s=1100, linewidth=0, ax=ax, zorder=13)
sns.scatterplot(data=hub, x="x", y="y", color=INK, s=650, linewidth=0, ax=ax, zorder=14)

# Value display — bold reading centered below gauge
ax.text(center[0], center[1] - 0.18, f"{value:g}%", ha="center", va="center", fontsize=32, fontweight="bold", color=INK)

# Context label — fontsize=11 for mobile legibility
ax.text(center[0], center[1] - 0.27, metric, ha="center", va="center", fontsize=11, color=INK_MUTED)

# Min / max scale endpoints
for vlabel, x_off in [(min_value, -1), (max_value, 1)]:
    ax.text(
        center[0] + x_off * radius, center[1] - 0.055, f"{vlabel}", ha="center", va="top", fontsize=10, color=INK_SOFT
    )

# Zone labels on arc — white text with PAGE_BG stroke (theme-adaptive halo)
zone_label_centers = [(lo + hi) / 2 for lo, hi in zip(zone_boundaries[:-1], zone_boundaries[1:], strict=True)]
for v_center, label in zip(zone_label_centers, zone_names, strict=True):
    angle = start_angle - (v_center - min_value) / value_range * angle_range
    rad = np.radians(angle)
    lx = center[0] + radius * np.cos(rad)
    ly = center[1] + radius * np.sin(rad)
    txt = ax.text(lx, ly, label, ha="center", va="center", fontsize=11, color="white", fontweight="bold", zorder=5)
    txt.set_path_effects([pe.withStroke(linewidth=2, foreground="#1A1A17")])

# Title
ax.set_title("gauge-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=16, color=INK)

# Canvas — pure coordinate space, no axes chrome
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_aspect("equal")
ax.axis("off")

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
