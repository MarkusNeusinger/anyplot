"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb
from matplotlib.path import Path
from matplotlib.ticker import MaxNLocator
from matplotlib.transforms import Bbox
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
    guide_colorbar,
    labs,
    scale_color_gradientn,
    scale_fill_identity,
    scale_size_identity,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp (marks stops): the bars are colored by their value
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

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
rev_min, rev_max = df[REVENUE].min(), df[REVENUE].max()


def shade(hex_color, amount):
    """Lighten (amount > 0, toward white) or darken (amount < 0, toward black)."""
    r, g, b = to_rgb(hex_color)
    if amount >= 0:
        r, g, b = (r + (1 - r) * amount, g + (1 - g) * amount, b + (1 - b) * amount)
    else:
        r, g, b = (r * (1 + amount), g * (1 + amount), b * (1 + amount))
    return to_hex((max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b))), keep_alpha=False).upper()


HEIGHT_SCALE = 3.5 / df[REVENUE].max()

# Build bars far-to-near (painter's algorithm) so nearer bars occlude farther ones
bars = [
    {"i": regions.index(row[REGION]), "j": quarters.index(row[QUARTER]), "revenue": row[REVENUE]}
    for _, row in df.iterrows()
]
bars.sort(key=lambda b: -(b["i"] + b["j"]))

faces = []
outlines, lid_centers = [], []
poly_id = 0
for bar in bars:
    i, j = bar["i"], bar["j"]
    x0, x1 = i + MARGIN, i + MARGIN + BAR_W
    y0, y1 = j + MARGIN, j + MARGIN + BAR_D
    h = bar["revenue"] * HEIGHT_SCALE
    base_color = to_hex(imprint_seq((bar["revenue"] - rev_min) / (rev_max - rev_min))).upper()
    top_color = shade(base_color, 0.35)
    left_color = shade(base_color, -0.10)
    right_color = shade(base_color, -0.35)

    # Top face — z = h
    top_corners = [(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)]
    # Left face — x = x0 (nearest vertical edge is (x0, y0))
    left_corners = [(x0, y0, 0), (x0, y1, 0), (x0, y1, h), (x0, y0, h)]
    # Right face — y = y0
    right_corners = [(x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h)]

    bar_outlines = []
    for corners, fill_hex in ((top_corners, top_color), (left_corners, left_color), (right_corners, right_color)):
        projected = [project(gx, gy, gz) for gx, gy, gz in corners]
        for order, (px, py) in enumerate(projected):
            faces.append({"poly_id": poly_id, "order": order, "px": px, "py": py, "fill_hex": fill_hex})
        bar_outlines.append(Path(projected + [projected[0]], closed=True))
        poly_id += 1
    outlines.append(bar_outlines)

    # Value label goes on the bar's own lid, see below
    lid_px, lid_py = project((x0 + x1) / 2, (y0 + y1) / 2, h)
    lid_centers.append((lid_px, lid_py, f"{bar['revenue']:.0f}", top_color, bar["revenue"]))

faces_df = pd.DataFrame(faces)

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

# Invisible proxy layer — a real geom on the 'color' aesthetic (independent of the 'fill'
# aesthetic used by the shaded faces) so the color bar shows the value ramp
legend_proxy_df = pd.DataFrame(
    [{"px": lid_px, "py": lid_py, REVENUE: value} for lid_px, lid_py, _, _, value in lid_centers]
)

# Theme-adaptive chrome — bespoke isometric canvas (no meaningful cartesian axes)
anyplot_theme = theme_void() + theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=10),
    legend_key_height=90,
    legend_key_width=16,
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
    + geom_point(legend_proxy_df, aes(x="px", y="py", color=REVENUE), size=0.001, alpha=0)
    + geom_text(tick_labels_df, aes(x="px", y="py", label="label"), color=INK_SOFT, size=8, ha="right")
    + geom_text(axis_title_df, aes(x="px", y="py", label="label"), color=INK, size=10, angle=90)
    + geom_text(region_ticks_df, aes(x="px", y="py", label="label"), color=INK_SOFT, size=8, angle=30)
    + geom_text(quarter_ticks_df, aes(x="px", y="py", label="label"), color=INK_SOFT, size=8, angle=-30)
    + geom_text(region_title_df, aes(x="px", y="py", label="label"), color=INK, size=10, angle=30, fontstyle="italic")
    + geom_text(quarter_title_df, aes(x="px", y="py", label="label"), color=INK, size=10, angle=-30, fontstyle="italic")
    + scale_fill_identity()
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        name=REVENUE.replace(" (", "\n("),
        guide=guide_colorbar(),
    )
    + coord_fixed(ratio=1)
    + labs(title="bar-3d-categorical · python · plotnine · anyplot.ai")
    + anyplot_theme
)

# Value labels sit on their own lid, just behind its center, in dark ink (contrast to every lid >= 4.5).
# The drawn panel gives the data units per inch, which turns a font size into a text box in data units.
fig = (plot + theme()).draw()
ax = fig.axes[0]
units_per_inch = fig.dpi / (ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0])
plt.close(fig)


def contrast(hex_a, hex_b):
    def lum(h):
        c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in to_rgb(h)]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    hi, lo = sorted((lum(hex_a), lum(hex_b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"
LABEL_SIZES = (8, 7.5, 7, 6.5, 6)  # pt, largest first; a label that fits at none of them is left out
LID_HALF_W = (BAR_W + BAR_D) / 2 * COS30
LID_HALF_H = (BAR_W + BAR_D) / 2 * SIN30
BEHIND = 0.04  # lift of the text above the lid's center
PAD = 0.03

value_labels = []
for n, (lid_px, lid_py, text, lid_color, _) in enumerate(lid_centers):
    nearer = [path for bar_outlines in outlines[n + 1 :] for path in bar_outlines]
    for size in LABEL_SIZES:
        half_w = len(text) * 0.62 * size / 72 * units_per_inch / 2 + PAD
        half_h = 0.72 * size / 72 * units_per_inch / 2 + PAD
        cy = lid_py + BEHIND
        on_lid = all(
            abs(sx * half_w) / LID_HALF_W + abs(cy - lid_py + sy * half_h) / LID_HALF_H <= 1
            for sx in (-1, 1)
            for sy in (-1, 1)
        )
        box = Bbox([[lid_px - half_w, cy - half_h], [lid_px + half_w, cy + half_h]])
        if on_lid and not any(path.intersects_bbox(box, filled=True) for path in nearer):
            ink = DARK_INK if contrast(lid_color, DARK_INK) >= contrast(lid_color, LIGHT_INK) else LIGHT_INK
            value_labels.append({"px": lid_px, "py": cy, "label": text, "size": size, "ink": ink})
            break

labels_df = pd.DataFrame(value_labels, columns=["px", "py", "label", "size", "ink"])
for ink in (DARK_INK, LIGHT_INK):
    subset = labels_df[labels_df["ink"] == ink]
    if len(subset):
        plot = plot + geom_text(
            subset, aes(x="px", y="py", label="label", size="size"), color=ink, fontweight="bold", show_legend=False
        )
plot = plot + scale_size_identity()

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
