"""anyplot.ai
gauge-basic: Basic Gauge Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-06
"""

import math
import os
from itertools import pairwise

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_manual,
    theme,
)


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ZONE_INKS = ("#FAF8F1", "#1A1A17")  # zone fills are theme-independent, so their label inks are too

# Imprint palette — semantic exception for gauge zones: the comfortable range is green, and the colour
# runs through amber (caution) to matte red (bad) with each zone's distance from the middle zone, so
# three zones are exactly amber, green and amber, and neighbours always differ.
ZONE_RAMP = [(0.0, "#009E73"), (0.5, "#DDCC77"), (1.0, "#AE3030")]
# A dial without thresholds has no zones: one grey track, the diverging marks midpoint that keeps 3:1
TRACK = "#6B6A63" if THEME == "light" else "#686762"

# Constants
ZONE_NAMES = ["Dry", "Comfortable", "Damp"]  # one name per zone, low to high; another zone count shows each range
SUBTITLE = "Relative humidity in the living room"
UNIT = "%"


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def label_ink(fill):
    """The light or dark zone ink with the higher WCAG contrast on the fill."""
    luminance = []
    for color in (fill, *ZONE_INKS):
        rgb = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        luminance.append(0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2] + 0.05)
    return ZONE_INKS[0] if luminance[1] / luminance[0] >= luminance[0] / luminance[2] else ZONE_INKS[1]


# Columns: set these to your table's column names
VALUE = "Relative humidity (%)"  # role: value
MIN_VALUE = "min_value"  # role: min_value
MAX_VALUE = "max_value"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2"]  # role: threshold_

# Data: replace this block with your own table, for example df = pd.read_csv("gauge.csv")
# An invented living-room reading; the limits 30 and 60 % are the US EPA's indoor humidity range
df = pd.DataFrame({VALUE: [38], MIN_VALUE: [0], MAX_VALUE: [100], THRESHOLDS[0]: [30], THRESHOLDS[1]: [60]})

# Plot: reads only df and the constants above
value = df[VALUE].iloc[0]
min_value = df[MIN_VALUE].iloc[0]
max_value = df[MAX_VALUE].iloc[0]
thresholds = df[THRESHOLDS].iloc[0].tolist()  # zone boundaries between min and max, ascending

# Gauge geometry parameters
inner_radius = 0.5
outer_radius = 1.0
points_per_degree = 2  # fine sampling keeps every arc and the hub smooth at 3200 px

zone_boundaries = [min_value, *thresholds, max_value]
n_zones = len(zone_boundaries) - 1
zone_ranges = [f"{start:g}–{end:g}" for start, end in pairwise(zone_boundaries)]
names_fit = len(ZONE_NAMES) == n_zones
zone_names = ZONE_NAMES if names_fit else zone_ranges
zone_tips = [
    f"{name}, {rng}{UNIT}" if names_fit else f"{rng}{UNIT}" for name, rng in zip(zone_names, zone_ranges, strict=True)
]
# The middle zone is the comfortable one; the further a zone lies from it, the closer its colour to red
middle = n_zones // 2
distances = [abs(i - middle) for i in range(n_zones)]
zone_fills = [ramp_color(ZONE_RAMP, d / max(max(distances), 2)) for d in distances] if n_zones > 1 else [TRACK]

# Build arc polygon for each zone (semi-circle: 180° → 0°)
polygons_data = []
for i in range(len(zone_boundaries) - 1):
    start_val = zone_boundaries[i]
    end_val = zone_boundaries[i + 1]

    start_ratio = (start_val - min_value) / (max_value - min_value)
    end_ratio = (end_val - min_value) / (max_value - min_value)
    start_angle = 180 - start_ratio * 180
    end_angle = 180 - end_ratio * 180

    n_points = max(12, round((start_angle - end_angle) * points_per_degree))
    angles = [math.radians(end_angle + (start_angle - end_angle) * j / n_points) for j in range(n_points + 1)]

    x_outer = [outer_radius * math.cos(a) for a in angles]
    y_outer = [outer_radius * math.sin(a) for a in angles]
    x_inner = [inner_radius * math.cos(a) for a in reversed(angles)]
    y_inner = [inner_radius * math.sin(a) for a in reversed(angles)]

    for j, (x, y) in enumerate(zip(x_outer + x_inner, y_outer + y_inner, strict=True)):
        polygons_data.append({"x": x, "y": y, "zone": zone_names[i], "tip": zone_tips[i], "index": i, "order": j})

df_polygons = pd.DataFrame(polygons_data)

# Needle
# A value beyond an end stops the needle there; the label keeps the true value
needle_ratio = min(max((value - min_value) / (max_value - min_value), 0), 1)
needle_angle = math.radians(180 - needle_ratio * 180)
needle_length = inner_radius - 0.05  # ends just short of the band, clear of the zone names
df_needle = pd.DataFrame(
    {
        "x": [0],
        "y": [0],
        "xend": [needle_length * math.cos(needle_angle)],
        "yend": [needle_length * math.sin(needle_angle)],
    }
)

# Pivot circle
circle_r = 0.08
circle_angles = [2 * math.pi * i / 180 for i in range(181)]
df_circle = pd.DataFrame(
    {"x": [circle_r * math.cos(a) for a in circle_angles], "y": [circle_r * math.sin(a) for a in circle_angles]}
)

# Text elements
df_label = pd.DataFrame({"x": [0], "y": [-0.22], "label": [f"{value:g}{UNIT}"]})
df_subtitle = pd.DataFrame({"x": [0], "y": [-0.40], "label": [SUBTITLE]})
# Every limit, the scale ends included, is numbered just outside the band at its boundary
limit_radius = 1.1 * outer_radius
limit_angles = [math.radians(180 - (b - min_value) / (max_value - min_value) * 180) for b in zone_boundaries]
df_limits = pd.DataFrame(
    {
        "x": [limit_radius * math.cos(a) for a in limit_angles],
        "y": [limit_radius * math.sin(a) for a in limit_angles],
        "label": [f"{b:g}" for b in zone_boundaries],
    }
)

zone_label_radius = 0.73
label_char_width = 0.045  # approximate width of one bold zone-label character, in dial radii
df_zone_labels_rows = []
for i, name in enumerate(zone_names):
    start_val = zone_boundaries[i]
    end_val = zone_boundaries[i + 1]
    # A zone too narrow for its label stays unlabelled, so labels never spill into a neighbour
    arc_length = zone_label_radius * math.pi * (end_val - start_val) / (max_value - min_value)
    if arc_length < len(name) * label_char_width:
        continue
    mid_ratio = ((start_val + end_val) / 2 - min_value) / (max_value - min_value)
    mid_angle = math.radians(180 - mid_ratio * 180)
    df_zone_labels_rows.append(
        {
            "x": zone_label_radius * math.cos(mid_angle),
            "y": zone_label_radius * math.sin(mid_angle),
            "label": name,
            "ink": label_ink(zone_fills[i]),
        }
    )
df_zone_labels = pd.DataFrame(df_zone_labels_rows)

plot = (
    ggplot()
    # Fill by zone name, so the HTML tooltip names the zone; group by position, so equal names never merge arcs
    + geom_polygon(
        aes(x="x", y="y", fill="zone", group="index"),
        data=df_polygons,
        color=PAGE_BG,
        size=0.75,
        tooltips=layer_tooltips().line("@tip"),
    )
    + scale_fill_manual(values=dict(zip(zone_names, zone_fills, strict=True)))
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=df_needle, color=INK, size=2.5)
    + geom_polygon(aes(x="x", y="y"), data=df_circle, fill=INK, color=INK, tooltips="none")
    + geom_text(aes(x="x", y="y", label="label"), data=df_label, size=14, color=INK, fontface="bold")
    + geom_text(aes(x="x", y="y", label="label"), data=df_subtitle, size=7, color=INK_MUTED)
    + geom_text(aes(x="x", y="y", label="label"), data=df_limits, size=7, color=INK_SOFT)
    + scale_color_identity()
    + labs(title="gauge-basic · python · letsplot · anyplot.ai")
    + coord_fixed(
        ratio=1, xlim=[-1.4 * outer_radius, 1.4 * outer_radius], ylim=[-0.55 * outer_radius, 1.15 * outer_radius]
    )
    + theme(
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_tooltip=element_blank(),
        panel_grid=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="none",
        plot_title=element_text(size=16, face="bold", color=INK),
    )
)
# Zone labels on the arc, each in the ink that reads on its fill; a single grey track has none
if n_zones > 1 and df_zone_labels_rows:
    plot += geom_text(aes(x="x", y="y", label="label", color="ink"), data=df_zone_labels, size=7, fontface="bold")
# Fixed aspect: a one-panel grid paints the whole canvas with the page color
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
