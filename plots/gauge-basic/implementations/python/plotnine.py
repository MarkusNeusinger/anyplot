"""anyplot.ai
gauge-basic: Basic Gauge Chart
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-26
"""

import os
import sys


# Avoid name collision: drop this script's directory from sys.path
# so `from plotnine import ...` resolves to the installed package.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _HERE]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_manual,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Zone names from the lowest to the highest reading (a household barometer's dial)
ZONE_NAMES_TABLE = ["Stormy", "Rain", "Change", "Fair", "Very dry"]
# House ramp for marks (Imprint, per theme): zones take steps beyond its green, teal to the high end
RAMP_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
GREEN_POS = [p for p, c in RAMP_MARKS if c == IMPRINT_PALETTE[0]][0]
PAGE_LIGHT, PAGE_DARK = "#FAF8F1", "#1A1A17"
INNER_RADIUS = 0.58
OUTER_RADIUS = 1.00
NAME_RADIUS = 0.82  # zone names sit mid-band, the needle ends in the band below them
NEEDLE_LENGTH = 0.68

# Columns: set these to your table's column names
VALUE = "Air Pressure at Sea Level (hPa)"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Limit 1", "Limit 2", "Limit 3", "Limit 4"]  # role: threshold_

# Data: replace this block with your own table, for example df = pd.read_csv("kpi.csv")
# one row: an invented barometer reading, its dial range and one column per zone boundary
# (limits 980, 1000, 1020 and 1040: the usual steps of a household barometer)
df = pd.DataFrame(
    {
        VALUE: [1027],
        MIN_VALUE: [960],
        MAX_VALUE: [1060],
        THRESHOLDS[0]: [980],
        THRESHOLDS[1]: [1000],
        THRESHOLDS[2]: [1020],
        THRESHOLDS[3]: [1040],
    }
)

# Plot: reads only df and the constants above
value = df[VALUE].iloc[0]
min_value = df[MIN_VALUE].iloc[0]
max_value = df[MAX_VALUE].iloc[0]
thresholds = sorted(df[THRESHOLDS].iloc[0].dropna().tolist())
inner_radius = INNER_RADIUS
outer_radius = OUTER_RADIUS
start_angle = np.pi
end_angle = 0.0

# One zone per threshold gap, colored in as many steps of the ramp beyond its green
n_zones = len(thresholds) + 1
if thresholds:
    ramp_pos = [p for p, _ in RAMP_MARKS]
    ramp_rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for _, c in RAMP_MARKS])
    # steps start well past the brand green so no zone reads green, and end at the ramp's high end
    first_pos = GREEN_POS + (1 - GREEN_POS) * 0.4
    step_pos = [first_pos + (1 - first_pos) * k / max(n_zones - 1, 1) for k in range(n_zones)]
    zone_rgb = [[np.interp(sp, ramp_pos, ramp_rgb[:, ch]) for ch in range(3)] for sp in step_pos]
    ZONE_COLORS = [f"#{int(round(r)):02X}{int(round(g)):02X}{int(round(b)):02X}" for r, g, b in zone_rgb]
    lin = [((np.array(rgb) / 255 + 0.055) / 1.055) ** 2.4 for rgb in zone_rgb]
    lum = [0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in lin]
    # label ink with the higher contrast against each fill (relative luminance 0.94 light page, 0.01 dark page)
    ZONE_LABEL_COLORS = [PAGE_DARK if (v + 0.05) / 0.06 > 0.99 / (v + 0.05) else PAGE_LIGHT for v in lum]
    ZONE_NAMES = [ZONE_NAMES_TABLE[i] if i < len(ZONE_NAMES_TABLE) else "" for i in range(n_zones)]
else:
    ZONE_COLORS = [INK_MUTED]  # without limits: one gray track
    ZONE_LABEL_COLORS = [PAGE_LIGHT]
    ZONE_NAMES = [""]

# Zone arc polygons
zone_bounds = [min_value, *thresholds, max_value]
zone_records = []
for i in range(len(ZONE_COLORS)):
    start_pct = (zone_bounds[i] - min_value) / (max_value - min_value)
    end_pct = (zone_bounds[i + 1] - min_value) / (max_value - min_value)
    start_ang = start_angle - start_pct * (start_angle - end_angle)
    end_ang = start_angle - end_pct * (start_angle - end_angle)
    n_pts = 60
    angles_outer = np.linspace(start_ang, end_ang, n_pts)
    angles_inner = np.linspace(end_ang, start_ang, n_pts)
    xs = np.concatenate([outer_radius * np.cos(angles_outer), inner_radius * np.cos(angles_inner)])
    ys = np.concatenate([outer_radius * np.sin(angles_outer), inner_radius * np.sin(angles_inner)])
    for j in range(len(xs)):
        zone_records.append({"x": xs[j], "y": ys[j], "zone": str(i)})

df_zones = pd.DataFrame(zone_records)

# Zone labels at arc midpoints — plotnine geom_text + scale_color_identity
zone_label_rows = []
for i in range(len(ZONE_COLORS)):
    mid_pct = ((zone_bounds[i] + zone_bounds[i + 1]) / 2 - min_value) / (max_value - min_value)
    ang = start_angle - mid_pct * (start_angle - end_angle)
    zone_label_rows.append(
        {
            "x": NAME_RADIUS * np.cos(ang),
            "y": NAME_RADIUS * np.sin(ang),
            "label": ZONE_NAMES[i],
            "text_color": ZONE_LABEL_COLORS[i],
        }
    )
df_zone_labels = pd.DataFrame(zone_label_rows)

# Needle pointing to current value; a value beyond an end stops the needle at that end
value_pct = min(max((value - min_value) / (max_value - min_value), 0.0), 1.0)
needle_angle = start_angle - value_pct * (start_angle - end_angle)
df_needle = pd.DataFrame(
    {"x": [0], "y": [0], "xend": [NEEDLE_LENGTH * np.cos(needle_angle)], "yend": [NEEDLE_LENGTH * np.sin(needle_angle)]}
)

# Tick marks and labels: majors at the two ends and at every limit
major_ticks = np.array([min_value, *thresholds, max_value])
minor_ticks = [t for t in np.linspace(min_value, max_value, 21) if not np.isclose(major_ticks, t).any()]

minor_tick_records = []
for tv in minor_ticks:
    pct = (tv - min_value) / (max_value - min_value)
    ang = start_angle - pct * (start_angle - end_angle)
    minor_tick_records.append(
        {
            "x": (outer_radius * 1.02) * np.cos(ang),
            "y": (outer_radius * 1.02) * np.sin(ang),
            "xend": (outer_radius * 1.05) * np.cos(ang),
            "yend": (outer_radius * 1.05) * np.sin(ang),
        }
    )

major_tick_records = []
label_records = []
for tv in major_ticks:
    pct = (tv - min_value) / (max_value - min_value)
    ang = start_angle - pct * (start_angle - end_angle)
    major_tick_records.append(
        {
            "x": (outer_radius * 1.02) * np.cos(ang),
            "y": (outer_radius * 1.02) * np.sin(ang),
            "xend": (outer_radius * 1.10) * np.cos(ang),
            "yend": (outer_radius * 1.10) * np.sin(ang),
        }
    )
    label_records.append(
        {"x": (outer_radius * 1.20) * np.cos(ang), "y": (outer_radius * 1.20) * np.sin(ang), "label": f"{tv:g}"}
    )

df_minor_ticks = pd.DataFrame(minor_tick_records)
df_major_ticks = pd.DataFrame(major_tick_records)
df_labels = pd.DataFrame(label_records)

# Center cap (two-layer for visual definition)
df_cap_outer = pd.DataFrame({"x": [0], "y": [0]})
df_cap_inner = pd.DataFrame({"x": [0], "y": [0]})

# Value display and context label
df_value = pd.DataFrame({"x": [0], "y": [-0.28], "label": [f"{value:g}"]})
df_context = pd.DataFrame({"x": [0], "y": [-0.50], "label": [VALUE]})

# Build plot — idiomatic plotnine: grammar-of-graphics layers + labs() title
# scale_color_identity maps zone label hex colors directly from data column
plot = (
    ggplot()
    + geom_polygon(aes(x="x", y="y", fill="zone", group="zone"), data=df_zones, color=PAGE_BG, size=0.6)
    + geom_text(aes(x="x", y="y", label="label", color="text_color"), data=df_zone_labels, size=7.5, fontweight="bold")
    + scale_color_identity()
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=df_minor_ticks, color=INK_SOFT, size=0.4)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=df_major_ticks, color=INK, size=0.8)
    + geom_text(aes(x="x", y="y", label="label"), data=df_labels, color=INK_SOFT, size=9, fontweight="bold")
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=df_needle, color=PAGE_BG, size=3.6, lineend="round"
    )
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=df_needle, color=INK, size=2.0, lineend="round")
    + geom_point(aes(x="x", y="y"), data=df_cap_outer, color=INK, size=7)
    + geom_point(aes(x="x", y="y"), data=df_cap_inner, color=PAGE_BG, size=2.5)
    + geom_text(aes(x="x", y="y", label="label"), data=df_value, color=INK, size=28, fontweight="bold")
    + geom_text(aes(x="x", y="y", label="label"), data=df_context, color=INK_MUTED, size=10)
    + scale_fill_manual(values=ZONE_COLORS, guide=None)
    + coord_fixed(ratio=1, xlim=(-1.40, 1.40), ylim=(-0.58, 1.27))
    + labs(title="gauge-basic · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, ha="center", margin={"t": 14, "b": 0}),
        legend_position="none",
        axis_text=element_blank(),
        axis_title=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
