""" anyplot.ai
donut-nested: Nested Donut Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
"""

import math
import os
import sys


# Remove the script's directory from sys.path to avoid circular imports
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != script_dir]

import pandas as pd  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.path import Path as MplPath  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_identity,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BORDER_COLOR = "#E8E6DC" if THEME == "light" else "#353531"

# Imprint palette: regions are an abstract category, so canonical order applies
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
INNER_RING = (45, 105)  # inner donut hole radius, inner ring outer radius
OUTER_RING = (112, 150)  # outer ring inner radius (gap for separation), outer radius
LABEL_INSET = 2  # data units of clearance between a label box and its wedge outline
LABEL_THRESHOLD = 100  # $M: outer segments below this get a legend entry instead
SMALL_SHARE_THRESHOLD = 0.15  # regions below this share get smaller, nudged labels
SHORT_NAMES = {
    "Middle East & Africa": "MEA",
    "Latin America": "LatAm",
}  # used where a long name would crowd its neighbor
FIGURE_WIDTH_IN = 6
X_RANGE_UNITS = 360  # matches scale_x_continuous limits below
UNITS_PER_INCH = X_RANGE_UNITS / FIGURE_WIDTH_IN

# Columns: set these to your table's column names
REGION = "Region"  # role: level_1
PRODUCT = "Product line"  # role: level_2
REVENUE = "Revenue ($M)"  # role: value

# Derived frame columns used by the plotnine layers
X = "x"  # role: extra
Y = "y"  # role: extra
SEGMENT = "segment"  # role: extra
FILL = "fill"  # role: extra
LABEL = "label"  # role: extra
LABEL_COLOR = "label_color"  # role: extra
SIZE = "size"  # role: extra
COLOR = "color"  # role: extra


def lighten_hex(hex_color, amount):
    """Blend a hex color toward white by `amount` (0-1) for a tonal family member."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    r = round(r + (255 - r) * amount)
    g = round(g + (255 - g) * amount)
    b = round(b + (255 - b) * amount)
    return f"#{r:02X}{g:02X}{b:02X}"


def contrast_text_color(hex_color):
    """Dark or light ink chosen from the wedge fill's own brightness, whatever the page theme."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    brightness = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return "#1A1A17" if brightness > 0.55 else "#F0EFE8"


def text_extents_units(text, font_size_pt, bold=False):
    """Rendered (width, height) of a label in data units, from real font metrics."""
    prop = FontProperties(size=font_size_pt, weight="bold" if bold else "normal")
    extents = TextPath((0, 0), text, size=font_size_pt, prop=prop).get_extents()
    return (extents.width / 72) * UNITS_PER_INCH, (extents.height / 72) * UNITS_PER_INCH


def label_fits(center_x, center_y, width, height, segment_path):
    """Whether a horizontal label's bounding box lies inside the wedge polygon."""
    half_w, half_h = width / 2 + LABEL_INSET, height / 2 + LABEL_INSET
    fracs = (-1, -0.5, 0, 0.5, 1)
    corners = [(center_x + fx * half_w, center_y + fy * half_h) for fx in fracs for fy in fracs]
    return bool(segment_path.contains_points(corners).all())


def create_annular_segment(start_angle, end_angle, inner_radius, outer_radius, n_points=50):
    """Create polygon points for an annular (donut) segment."""
    # Add small gap between segments
    gap = 0.02
    start_angle += gap
    end_angle -= gap

    points = []
    # Inner arc (from start to end)
    for angle in [start_angle + (end_angle - start_angle) * i / (n_points - 1) for i in range(n_points)]:
        points.append((inner_radius * math.cos(angle), inner_radius * math.sin(angle)))

    # Outer arc (from end back to start)
    for angle in [end_angle + (start_angle - end_angle) * i / (n_points - 1) for i in range(n_points)]:
        points.append((outer_radius * math.cos(angle), outer_radius * math.sin(angle)))

    # Close the polygon
    points.append(points[0])
    return points


# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
# Global technology revenue ($M) by region (inner ring) and product line (outer ring)
df = pd.DataFrame(
    [
        (region, product, value)
        for region, children in {
            "North America": [("Software", 420), ("Hardware", 260), ("Cloud Services", 240), ("Support", 130)],
            "Asia Pacific": [
                ("Software", 310),
                ("Hardware", 220),
                ("Cloud Services", 180),
                ("Consulting", 110),
                ("Support", 70),
            ],
            "Europe": [("Software", 300), ("Cloud Services", 270), ("Hardware", 190)],
            "Latin America": [("Software", 180), ("Hardware", 140)],
            "Middle East & Africa": [("Hardware", 150), ("Cloud Services", 90), ("Support", 70)],
        }.items()
        for product, value in children
    ],
    columns=[REGION, PRODUCT, REVENUE],
)

# Plot: reads only df and the constants above
parent_list = df[REGION].unique().tolist()
n_parents = len(parent_list)
data = {parent: list(zip(g[PRODUCT], g[REVENUE], strict=True)) for parent, g in df.groupby(REGION, sort=False)}
parent_totals = {parent: sum(v for _, v in children) for parent, children in data.items()}
grand_total = sum(parent_totals.values())

# Imprint families: each parent's hue plus lighter tonal shades for its children
color_families = {}
for i, parent in enumerate(parent_list):
    n_children = len(data[parent])
    base_color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    tints = [lighten_hex(base_color, (j / n_children) * 0.6) for j in range(n_children)]
    color_families[parent] = (base_color, tints)

inner_ring_inner, inner_ring_outer = INNER_RING
outer_ring_inner, outer_ring_outer = OUTER_RING

# Polygon data for the inner ring (regions)
inner_rows = []
current_angle = math.pi / 2  # Start at top (12 o'clock)
parent_angles = {}

for parent in parent_list:
    sweep = (parent_totals[parent] / grand_total) * 2 * math.pi
    end_angle = current_angle - sweep  # Clockwise
    parent_angles[parent] = (current_angle, end_angle)

    points = create_annular_segment(end_angle, current_angle, inner_ring_inner, inner_ring_outer)
    for order, (x, y) in enumerate(points):
        inner_rows.append({X: x, Y: y, SEGMENT: parent, "order": order, FILL: color_families[parent][0]})

    current_angle = end_angle

inner_df = pd.DataFrame(inner_rows)

# Polygon data for the outer ring (product lines). Segments at or above
# LABEL_THRESHOLD get an inline label that fits the wedge; the rest fall back
# to a legend entry ("labels on larger segments, legend for smaller ones").
outer_rows = []
outer_labels = []
legend_entries = []

# Font sizes tried largest first, each at several radii (outermost first)
# before falling back to the legend, so a label never spills over a neighbor.
outer_label_font_sizes = [7, 6, 5.5, 5]
outer_label_radius_candidates = list(range(outer_ring_outer - 5, outer_ring_inner + 5, -5)) + [outer_ring_inner + 6]

for parent, children in data.items():
    parent_start, parent_end = parent_angles[parent]
    parent_total = parent_totals[parent]
    child_current_angle = parent_start
    child_colors = color_families[parent][1]

    for i, (child_name, child_value) in enumerate(children):
        child_sweep = (child_value / parent_total) * (parent_start - parent_end)
        child_end_angle = child_current_angle - child_sweep
        color = child_colors[i]

        points = create_annular_segment(child_end_angle, child_current_angle, outer_ring_inner, outer_ring_outer)
        segment_id = f"{parent}_{child_name}"

        for order, (x, y) in enumerate(points):
            outer_rows.append({X: x, Y: y, SEGMENT: segment_id, "order": order, FILL: color})

        if child_value >= LABEL_THRESHOLD:
            mid_angle = (child_current_angle + child_end_angle) / 2
            segment_path = MplPath(points)

            placement = None
            for font_size in outer_label_font_sizes:
                text_w, text_h = text_extents_units(child_name, font_size)
                for radius in outer_label_radius_candidates:
                    cx, cy = radius * math.cos(mid_angle), radius * math.sin(mid_angle)
                    if label_fits(cx, cy, text_w, text_h, segment_path):
                        placement = (cx, cy, font_size)
                        break
                if placement is not None:
                    break

            if placement is None:
                legend_entries.append((parent, child_name, color))
            else:
                label_x, label_y, fitted_size = placement
                outer_labels.append(
                    {
                        X: label_x,
                        Y: label_y,
                        LABEL: child_name,
                        LABEL_COLOR: contrast_text_color(color),
                        SIZE: fitted_size,
                    }
                )
        else:
            legend_entries.append((parent, child_name, color))

        child_current_angle = child_end_angle

outer_df = pd.DataFrame(outer_rows)
outer_label_df = pd.DataFrame(outer_labels, columns=[X, Y, LABEL, LABEL_COLOR, SIZE])

# Inner ring labels (region name + revenue share). Name and value are stacked by
# a fixed cartesian dy; small-share regions get a smaller font, the short name
# and a mid-angle nudged away from any small-share neighbor.
inner_label_radius = (inner_ring_inner + inner_ring_outer) / 2 - 6
label_dy = 8
small_share_label_radius = (inner_ring_inner + inner_ring_outer) / 2 + 3
small_share_name_size = 6
small_share_value_size = 5
small_share_angle_nudge = math.radians(3)
parent_shares = {p: parent_totals[p] / grand_total for p in parent_list}

inner_name_labels = []
inner_value_labels = []
for idx, parent in enumerate(parent_list):
    start_angle, end_angle = parent_angles[parent]
    mid_angle = (start_angle + end_angle) / 2
    share = parent_shares[parent]
    is_small = share < SMALL_SHARE_THRESHOLD
    if is_small:
        next_parent = parent_list[(idx + 1) % n_parents]
        prev_parent = parent_list[(idx - 1) % n_parents]
        if parent_shares[next_parent] < SMALL_SHARE_THRESHOLD:
            mid_angle += small_share_angle_nudge  # away from the next small segment
        if parent_shares[prev_parent] < SMALL_SHARE_THRESHOLD:
            mid_angle -= small_share_angle_nudge  # away from the previous small segment
    this_radius = small_share_label_radius if is_small else inner_label_radius
    label_x = this_radius * math.cos(mid_angle)
    label_y = this_radius * math.sin(mid_angle)
    fill_ink = contrast_text_color(color_families[parent][0])
    name_text = SHORT_NAMES.get(parent, parent) if is_small else parent
    inner_name_labels.append(
        {X: label_x, Y: label_y + label_dy, LABEL: name_text, LABEL_COLOR: fill_ink, "small": is_small}
    )
    inner_value_labels.append(
        {
            X: label_x,
            Y: label_y - label_dy,
            LABEL: f"${parent_totals[parent]:,}M · {share * 100:.0f}%",
            LABEL_COLOR: fill_ink,
            "small": is_small,
        }
    )

inner_name_df_all = pd.DataFrame(inner_name_labels)
inner_value_df_all = pd.DataFrame(inner_value_labels)
inner_name_df = inner_name_df_all[~inner_name_df_all["small"]]
inner_name_small_df = inner_name_df_all[inner_name_df_all["small"]]
inner_value_df = inner_value_df_all[~inner_value_df_all["small"]]
inner_value_small_df = inner_value_df_all[inner_value_df_all["small"]]

# Legend for outer-ring segments below LABEL_THRESHOLD, or whose label didn't
# fit its arc: a swatch + text row per entry in the margin below the donut. The
# row height shrinks (to a legible floor) so the rows stay above legend_bottom_y.
legend_swatch_x = -160
legend_text_x = -147
legend_start_y = -160
legend_bottom_y = -194
legend_row_height = (
    min(14, (legend_start_y - legend_bottom_y) / (len(legend_entries) - 1)) if len(legend_entries) > 1 else 14
)

legend_swatch_df = pd.DataFrame(
    [
        {X: legend_swatch_x, Y: legend_start_y - i * legend_row_height, COLOR: color}
        for i, (_, _, color) in enumerate(legend_entries)
    ],
    columns=[X, Y, COLOR],
)
legend_text_df = pd.DataFrame(
    [
        {
            X: legend_text_x,
            Y: legend_start_y - i * legend_row_height,
            LABEL: f"{SHORT_NAMES.get(parent, parent)} · {child}",
        }
        for i, (parent, child, _) in enumerate(legend_entries)
    ],
    columns=[X, Y, LABEL],
)

# Title: mandated format only; the inner-ring labels already tell the story
title_text = "donut-nested · python · plotnine · anyplot.ai"
title_ratio = 67 / len(title_text) if len(title_text) > 67 else 1.0
title_fontsize = max(round(12 * title_ratio), 8)

plot = (
    ggplot()
    # Inner ring (regions)
    + geom_polygon(aes(x=X, y=Y, group=SEGMENT, fill=FILL), data=inner_df, color=BORDER_COLOR, size=0.5, alpha=0.95)
    # Outer ring (product lines)
    + geom_polygon(aes(x=X, y=Y, group=SEGMENT, fill=FILL), data=outer_df, color=BORDER_COLOR, size=0.5, alpha=0.9)
    # Inner ring labels: region name and value as independently positioned rows
    + geom_text(aes(x=X, y=Y, label=LABEL, color=LABEL_COLOR), data=inner_name_df, size=8, fontweight="bold")
    + geom_text(aes(x=X, y=Y, label=LABEL, color=LABEL_COLOR), data=inner_value_df, size=6)
    + geom_text(
        aes(x=X, y=Y, label=LABEL, color=LABEL_COLOR),
        data=inner_name_small_df,
        size=small_share_name_size,
        fontweight="bold",
    )
    + geom_text(aes(x=X, y=Y, label=LABEL, color=LABEL_COLOR), data=inner_value_small_df, size=small_share_value_size)
    # Outer ring labels: per-wedge text color and per-label fitted font size
    + geom_text(aes(x=X, y=Y, label=LABEL, color=LABEL_COLOR, size=SIZE), data=outer_label_df)
    # Manual legend (swatch + name) for the outer segments without an inline label
    + geom_point(aes(x=X, y=Y, color=COLOR), data=legend_swatch_df, size=4.5, shape="s")
    + geom_text(aes(x=X, y=Y, label=LABEL), data=legend_text_df, size=5.5, color=INK_SOFT, ha="left", va="center")
    + scale_fill_identity()
    + scale_color_identity()
    + scale_size_identity()
    # Fixed aspect ratio for proper circles
    + coord_fixed(ratio=1)
    # Asymmetric y range reserves margin below the donut for the legend rows
    + scale_x_continuous(limits=(-180, 180))
    + scale_y_continuous(limits=(-196, 158))
    + labs(title=title_text)
    # Clean theme with adaptive background, canonical 2400x2400 square canvas
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_fontsize, ha="center", color=INK),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        legend_position="none",
    )
)

# Save
output_path = os.path.join(script_dir, f"plot-{THEME}.png")
plot.save(output_path, dpi=400, width=6, height=6, units="in")
