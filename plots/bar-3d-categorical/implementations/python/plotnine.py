""" anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    guide_legend,
    labs,
    scale_color_manual,
    scale_fill_identity,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants — isometric view (elevation ~30 deg, azimuth ~45 deg, see specification.md "Notes")
COS30 = np.cos(np.radians(30))
SIN30 = np.sin(np.radians(30))
CELL, BAR_W, BAR_D = 1.0, 0.6, 0.6
MARGIN = (CELL - BAR_W) / 2


def project(gx, gy, gz):
    px = (gx - gy) * COS30
    py = (gx + gy) * SIN30 + gz
    return px, py


# Columns: set these to your table's column names
REGION = "Region"  # role: x_category
QUARTER = "Quarter"  # role: y_category
REVENUE = "Quarterly revenue ($K)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
np.random.seed(42)
region_baseline = {"North": 62, "South": 48, "East": 70, "West": 55, "Central": 80}
quarter_growth = {"Q1": 0, "Q2": 4, "Q3": 9, "Q4": 15}
records = []
for region, baseline in region_baseline.items():
    for quarter, growth in quarter_growth.items():
        records.append(
            {REGION: region, QUARTER: quarter, REVENUE: round(baseline + growth + np.random.normal(0, 3), 1)}
        )
df = pd.DataFrame(records)

# Plot: reads only df and the constants above
regions = df[REGION].unique().tolist()
quarters = df[QUARTER].unique().tolist()
region_color_map = {region: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, region in enumerate(regions)}


def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(rgb):
    clamped = (max(0.0, min(1.0, c)) for c in rgb)
    r, g, b = (round(c * 255) for c in clamped)
    return f"#{r:02X}{g:02X}{b:02X}"


def shade(hex_color, amount):
    """Lighten (amount > 0, toward white) or darken (amount < 0, toward black)."""
    r, g, b = hex_to_rgb(hex_color)
    if amount >= 0:
        r, g, b = (r + (1 - r) * amount, g + (1 - g) * amount, b + (1 - b) * amount)
    else:
        r, g, b = (r * (1 + amount), g * (1 + amount), b * (1 + amount))
    return rgb_to_hex((r, g, b))


HEIGHT_SCALE = 3.5 / df[REVENUE].max()

# Build bars far-to-near (painter's algorithm) so nearer bars occlude farther ones
bars = [
    {"i": regions.index(row[REGION]), "j": quarters.index(row[QUARTER]), "revenue": row[REVENUE]}
    for _, row in df.iterrows()
]
bars.sort(key=lambda b: -(b["i"] + b["j"]))

faces = []
value_labels = []
poly_id = 0
for bar in bars:
    i, j = bar["i"], bar["j"]
    x0, x1 = i + MARGIN, i + MARGIN + BAR_W
    y0, y1 = j + MARGIN, j + MARGIN + BAR_D
    h = bar["revenue"] * HEIGHT_SCALE
    base_color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    top_color = shade(base_color, 0.35)
    left_color = shade(base_color, -0.10)
    right_color = shade(base_color, -0.35)

    # Top face — z = h
    top_corners = [(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)]
    # Left face — x = x0 (nearest vertical edge is (x0, y0))
    left_corners = [(x0, y0, 0), (x0, y1, 0), (x0, y1, h), (x0, y0, h)]
    # Right face — y = y0
    right_corners = [(x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h)]

    for corners, fill_hex in ((top_corners, top_color), (left_corners, left_color), (right_corners, right_color)):
        for order, (gx, gy, gz) in enumerate(corners):
            px, py = project(gx, gy, gz)
            faces.append({"poly_id": poly_id, "order": order, "px": px, "py": py, "fill_hex": fill_hex})
        poly_id += 1

    # Value label above the bar top (only feasible for grids under 25 bars, see spec Notes)
    label_px, label_py = project((x0 + x1) / 2, (y0 + y1) / 2, h)
    value_labels.append({"px": label_px, "py": label_py + 0.18, "label": f"{bar['revenue']:.0f}"})

faces_df = pd.DataFrame(faces)
labels_df = pd.DataFrame(value_labels)

# Base-plane grid lines (relate bars to their categorical position)
grid_lines = []
line_id = 0
for i in range(len(regions) + 1):
    for gy in (0, len(quarters)):
        px, py = project(i, gy, 0)
        grid_lines.append({"line_id": line_id, "px": px, "py": py})
    line_id += 1
for j in range(len(quarters) + 1):
    for gx in (0, len(regions)):
        px, py = project(gx, j, 0)
        grid_lines.append({"line_id": line_id, "px": px, "py": py})
    line_id += 1
grid_df = pd.DataFrame(grid_lines)

# Vertical value axis on the left corner of the base plane, starting at zero
value_ticks = MaxNLocator(nbins=6, steps=[1, 2, 5, 10]).tick_values(0, df[REVENUE].max())
value_ticks = value_ticks[: np.searchsorted(value_ticks, df[REVENUE].max()) + 1]
axis_x, axis_y = 0, len(quarters)
axis_df = pd.DataFrame(
    [
        {"line_id": 0, "px": project(axis_x, axis_y, 0)[0], "py": project(axis_x, axis_y, 0)[1]},
        {
            "line_id": 0,
            "px": project(axis_x, axis_y, value_ticks[-1] * HEIGHT_SCALE)[0],
            "py": project(axis_x, axis_y, value_ticks[-1] * HEIGHT_SCALE)[1],
        },
    ]
)
tick_marks, tick_labels = [], []
for k, v in enumerate(value_ticks):
    px, py = project(axis_x, axis_y, v * HEIGHT_SCALE)
    tick_marks += [{"line_id": k, "px": px, "py": py}, {"line_id": k, "px": px - 0.1, "py": py}]
    tick_labels.append({"px": px - 0.18, "py": py, "label": f"{v:.0f}"})
tick_marks_df = pd.DataFrame(tick_marks)
tick_labels_df = pd.DataFrame(tick_labels)
axis_title_px, axis_title_py = project(axis_x, axis_y, value_ticks[-1] * HEIGHT_SCALE / 2)
axis_title_df = pd.DataFrame([{"px": axis_title_px - 0.75, "py": axis_title_py, "label": REVENUE}])

# Category tick labels and axis titles along the two front edges of the base plane
region_ticks_df = pd.DataFrame(
    [dict(zip(("px", "py"), project(i + 0.5, -0.3, 0), strict=True), label=region) for i, region in enumerate(regions)]
)
quarter_ticks_df = pd.DataFrame(
    [
        dict(zip(("px", "py"), project(-0.3, j + 0.5, 0), strict=True), label=quarter)
        for j, quarter in enumerate(quarters)
    ]
)
region_title_df = pd.DataFrame(
    [dict(zip(("px", "py"), project(len(regions) / 2, -0.95, 0), strict=True), label=REGION)]
)
quarter_title_df = pd.DataFrame(
    [dict(zip(("px", "py"), project(-0.95, len(quarters) / 2, 0), strict=True), label=QUARTER)]
)

# Invisible legend-proxy layer — a real geom on the 'color' aesthetic (independent of the
# 'fill' aesthetic used by the shaded faces) so the legend swatch shows the true region color
legend_proxy_df = pd.DataFrame(
    [
        {
            "px": project(i + 0.5, MARGIN + BAR_D / 2, 0.05)[0],
            "py": project(i + 0.5, MARGIN + BAR_D / 2, 0.05)[1],
            REGION: region,
        }
        for i, region in enumerate(regions)
    ]
)

# Theme-adaptive chrome — bespoke isometric canvas (no meaningful cartesian axes)
anyplot_theme = theme_void() + theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=10),
    plot_title=element_text(color=INK, size=12, weight="bold", ha="center"),
    plot_margin_top=0.05,
    legend_margin=8,
    legend_position="right",
    figure_size=(8, 4.5),
)

plot = (
    ggplot()
    + geom_path(grid_df, aes(x="px", y="py", group="line_id"), color=INK_SOFT, alpha=0.2, size=0.4)
    + geom_polygon(
        faces_df, aes(x="px", y="py", group="poly_id", fill="fill_hex"), color=PAGE_BG, size=0.3, show_legend=False
    )
    + geom_path(axis_df, aes(x="px", y="py", group="line_id"), color=INK_SOFT, size=0.5)
    + geom_path(tick_marks_df, aes(x="px", y="py", group="line_id"), color=INK_SOFT, size=0.5)
    + geom_point(legend_proxy_df, aes(x="px", y="py", color=REGION), size=0.001, alpha=0)
    + geom_text(labels_df, aes(x="px", y="py", label="label"), color="#1A1A17", size=8, fontweight="bold")
    + geom_text(tick_labels_df, aes(x="px", y="py", label="label"), color=INK_SOFT, size=8, ha="right")
    + geom_text(axis_title_df, aes(x="px", y="py", label="label"), color=INK, size=10, angle=90)
    + geom_text(region_ticks_df, aes(x="px", y="py", label="label"), color=INK_SOFT, size=8, angle=30)
    + geom_text(quarter_ticks_df, aes(x="px", y="py", label="label"), color=INK_SOFT, size=8, angle=-30)
    + geom_text(region_title_df, aes(x="px", y="py", label="label"), color=INK, size=10, angle=30, fontstyle="italic")
    + geom_text(quarter_title_df, aes(x="px", y="py", label="label"), color=INK, size=10, angle=-30, fontstyle="italic")
    + scale_fill_identity()
    + scale_color_manual(
        values=region_color_map,
        name=REGION,
        breaks=regions,
        guide=guide_legend(override_aes={"size": 5, "alpha": 1, "shape": "s"}),
    )
    + coord_fixed(ratio=1)
    + labs(title="bar-3d-categorical · python · plotnine · anyplot.ai")
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
