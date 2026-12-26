""" anyplot.ai
gauge-basic: Basic Gauge Chart
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-26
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
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb


# Imprint palette chrome — theme-adaptive
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
TRACK = "#D9D6CA" if THEME == "light" else "#3A3A35"  # neutral track of a dial without limits

# Imprint semantic anchors: green (good) -> amber (caution) -> red (bad), identical in both themes
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ZONE_ANCHORS = [IMPRINT_PALETTE[0], "#DDCC77", "#AE3030"]
LETTER_DARK = "#1A1A17"  # plain letters on a light zone, the same in both themes
LETTER_LIGHT = "#FAF8F1"  # plain letters on a dark zone

# Columns: set these to your table's column names
VALUE = "Value"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2"]  # role: threshold_
# The zone names sit in one column, low to high, separated by "|"
ZONE_NAMES = "Zone names"  # role: extra
METRIC = "Metric"  # role: extra
ZONES = "Zone"  # name of the zone column built below the Data block

# Data: replace this block with your own table, for example df = pd.read_csv("gauge.csv")
# One row: the value, the scale ends, one column per limit, one name per zone and the measure.
# The limits 70 and 90 are common warning and alarm levels in server monitoring.
df = pd.DataFrame(
    {
        VALUE: [78],
        MIN_VALUE: [0],
        MAX_VALUE: [100],
        THRESHOLDS[0]: [70],
        THRESHOLDS[1]: [90],
        ZONE_NAMES: ["Normal|High|Critical"],
        METRIC: ["CPU Load (%)"],
    }
)

# Plot
value = float(df[VALUE].iloc[0]) if pd.notna(df[VALUE].iloc[0]) else np.nan
min_value = float(df[MIN_VALUE].iloc[0])
max_value = float(df[MAX_VALUE].iloc[0])
metric = df[METRIC].iloc[0]
thresholds = sorted(float(t) for t in (df[col].iloc[0] for col in THRESHOLDS if col in df) if pd.notna(t))
n_zones = len(thresholds) + 1
zone_names = str(df[ZONE_NAMES].iloc[0]).split("|") if ZONE_NAMES in df and pd.notna(df[ZONE_NAMES].iloc[0]) else []
zone_names = (zone_names + [""] * n_zones)[:n_zones] if thresholds else [""]
value_range = max_value - min_value
needle_value = np.clip(value, min_value, max_value)  # a value beyond an end stops the needle there

# Gauge geometry in half-inch units: the half circle spans the 16 x 9 unit canvas
cx, cy = 8.0, 2.3
r_out, r_in = 5.8, 3.6
r_mid = (r_in + r_out) / 2
r_name = r_out - 0.95  # zone names sit in the outer part of the band
r_tip = r_in + 0.45  # the needle ends in the inner part of the band, below the names
hub_r = 0.4

zone_boundaries = [min_value, *thresholds, max_value]
if thresholds:
    zone_colors = [
        to_hex(c) for c in LinearSegmentedColormap.from_list("zones", ZONE_ANCHORS)(np.linspace(0, 1, n_zones))
    ]
else:
    zone_colors = [TRACK]


def angle_of(v):
    """Angle in radians of a scale value: the minimum at the left end, the maximum at the right end."""
    return np.pi * (1 - (np.asarray(v, dtype=float) - min_value) / value_range)


def luminance(hex_color):
    """Relative luminance of a colour, to pick dark or light letters by contrast."""
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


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

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_position([0, 0, 1, 1])
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.set_aspect("equal")
ax.axis("off")
pt_per_unit = (ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]) * 72 / fig.dpi

# Arc zones: one sns.lineplot call draws the bands as thick butt-capped lines, one hue per zone
arc = pd.concat(
    [
        pd.DataFrame(
            {
                "x": cx + r_mid * np.cos(angle_of(np.linspace(lo, hi, 120))),
                "y": cy + r_mid * np.sin(angle_of(np.linspace(lo, hi, 120))),
                ZONES: f"zone {i}",
            }
        )
        for i, (lo, hi) in enumerate(zip(zone_boundaries[:-1], zone_boundaries[1:], strict=True))
    ]
)
zone_palette = {f"zone {i}": color for i, color in enumerate(zone_colors)}
sns.lineplot(
    data=arc,
    x="x",
    y="y",
    hue=ZONES,
    palette=zone_palette,
    sort=False,
    estimator=None,
    legend=False,
    linewidth=(r_out - r_in) * pt_per_unit,
    solid_capstyle="butt",
    ax=ax,
    zorder=2,
)

# Zone boundary dividers and needle: line segments through sns.lineplot, one unit per segment
segments = []
for threshold in thresholds:
    for r in (r_in, r_out):
        segments.append(
            (f"divider {threshold}", cx + r * np.cos(angle_of(threshold)), cy + r * np.sin(angle_of(threshold)))
        )
needle_angle = angle_of(needle_value)
segments += [("needle", cx, cy), ("needle", cx + r_tip * np.cos(needle_angle), cy + r_tip * np.sin(needle_angle))]
lines = pd.DataFrame(segments, columns=["segment", "x", "y"])
dividers = lines[lines["segment"] != "needle"]
if len(dividers):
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

# Needle: ink line from the hub centre with a page-colored edge, so it stands off the zone it ends in
sns.lineplot(
    data=lines[lines["segment"] == "needle"],
    x="x",
    y="y",
    estimator=None,
    sort=False,
    color=INK,
    linewidth=5,
    solid_capstyle="round",
    ax=ax,
    zorder=12,
)
ax.lines[-1].set_path_effects([pe.Stroke(linewidth=10, foreground=PAGE_BG), pe.Normal()])

# Hub: one ink disc on the needle's start, no gap between the two
hub = pd.DataFrame({"x": [cx], "y": [cy]})
sns.scatterplot(data=hub, x="x", y="y", color=INK, s=(2 * hub_r * pt_per_unit) ** 2, linewidth=0, ax=ax, zorder=14)

# Value display — bold reading centered below the hub, the measure's name under it
ax.text(cx, cy - 1.0, f"{value:g}", ha="center", va="center", fontsize=32, fontweight="bold", color=INK)
ax.text(cx, cy - 1.8, metric, ha="center", va="center", fontsize=14, color=INK_MUTED)

# Scale numbers just outside the arc: both ends and every limit
for v in zone_boundaries:
    a = float(angle_of(v))
    ca, sa = np.cos(a), np.sin(a)
    ax.text(
        cx + (r_out + 0.3) * ca,
        cy + (r_out + 0.3) * sa,
        f"{v:g}",
        ha="right" if ca < -0.3 else "left" if ca > 0.3 else "center",
        va="bottom" if sa > 0.3 else "center",
        fontsize=13,
        color=INK_SOFT,
    )

# Zone names whole inside their zones, in plain dark or light letters chosen by contrast with the fill
if thresholds:
    for lo, hi, name, fill in zip(zone_boundaries[:-1], zone_boundaries[1:], zone_names, zone_colors, strict=True):
        a = float(angle_of((lo + hi) / 2))
        letters = LETTER_DARK if luminance(fill) > 0.18 else LETTER_LIGHT
        ax.text(
            cx + r_name * np.cos(a),
            cy + r_name * np.sin(a),
            name,
            ha="center",
            va="center",
            fontsize=13,
            fontweight="bold",
            color=letters,
            zorder=5,
        )

# Title
ax.text(cx, 8.55, "gauge-basic · python · seaborn · anyplot.ai", ha="center", va="center", fontsize=12, color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
