""" anyplot.ai
swarm-basic: Basic Swarm Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Performance Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
# Employee performance scores by department, clamped to a plausible 0-100 scale
np.random.seed(42)
departments = ["Engineering", "Marketing", "Sales", "Operations"]
means = [82, 75, 78, 70]
spreads = [7, 9, 10, 8]
counts = [45, 50, 40, 55]
df = pd.DataFrame(
    {
        DEPARTMENT: np.repeat(departments, counts),
        SCORE: np.concatenate(
            [np.clip(np.random.normal(m, s, n), 0, 100) for m, s, n in zip(means, spreads, counts, strict=True)]
        ),
    }
)

# Plot
groups = list(dict.fromkeys(df[DEPARTMENT]))
Y_MIN = 10 * np.floor(df[SCORE].min() / 10)
Y_MAX = 10 * np.ceil(df[SCORE].max() / 10)

# Style - source-pixel sizes for a 3200x1800 canvas (see prompts/library/pygal.md)
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[: len(groups)]) + (INK,),  # last color reserved for the Group Mean marker
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=44,
    opacity=0.75,
    opacity_hover=1.0,
    stroke_width=2.5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="swarm-basic · python · pygal · anyplot.ai",
    x_title=DEPARTMENT,
    y_title=SCORE,
    show_legend=True,
    legend_at_bottom=True,
    stroke=False,
    dots_size=10,
    show_x_guides=False,
    show_y_guides=True,
    xrange=(0.5, len(groups) + 0.5),
    range=(Y_MIN, Y_MAX),
    margin=40,
    margin_right=20,
)
chart.config.css = [
    "file://style.css",
    "file://graph.css",
    f"inline:.serie-{len(groups)} .dot {{ fill: none !important; stroke: {INK} !important; stroke-width: 6px !important; opacity: 1 }}",
    # Tooltip: department and score at legend size; series title and x label hidden
    "inline:.tooltip .value { font-size: 1em !important }",
    "inline:.tooltip .legend, .tooltip .x_label { display: none }",
]

# Beeswarm algorithm - spreads points horizontally to avoid overlap.
# Collision thresholds are derived per-axis from the actual rendered dot
# footprint (dots_size in px) against each axis's own data-unit-per-pixel
# scale, so a 10px dot compares correctly whether it's a few hundredths of an
# x-unit wide (category axis spans len(groups) units over ~2900 plot px)
# or ~0.6 y-units tall (value axis spans Y_MAX-Y_MIN over ~1270 plot px).
PLOT_WIDTH_PX = 2900
PLOT_HEIGHT_PX = 1270
DOT_RADIUS_PX = 10
SPACING_PX = 4

x_unit_per_px = len(groups) / PLOT_WIDTH_PX
y_unit_per_px = (Y_MAX - Y_MIN) / PLOT_HEIGHT_PX
min_dist_x = 2 * DOT_RADIUS_PX * x_unit_per_px + SPACING_PX * x_unit_per_px
min_dist_y = 2 * DOT_RADIUS_PX * y_unit_per_px + SPACING_PX * y_unit_per_px
step_x = DOT_RADIUS_PX * x_unit_per_px + SPACING_PX * x_unit_per_px / 2

for cat_idx, category in enumerate(groups):
    values = df.loc[df[DEPARTMENT] == category, SCORE].to_numpy()
    center_x = cat_idx + 1

    placed = []
    for y in np.sort(values):
        y = float(y)
        x = center_x
        offset = 0
        direction = 1

        while True:
            test_x = center_x + offset * direction
            overlap = False
            for px, py in placed:
                if abs(y - py) < min_dist_y and abs(test_x - px) < min_dist_x:
                    overlap = True
                    break
            if not overlap:
                x = test_x
                break
            if direction == 1:
                direction = -1
            else:
                direction = 1
                offset += step_x

        placed.append((x, y))

    # Tooltip shows the department and the score only, never the sideways position
    chart.add(
        str(category), [{"value": p, "label": str(category), "formatter": lambda pt: f"{pt[1]:.1f}"} for p in placed]
    )

# Group mean markers - subtle reference points per category (neutral anchor color)
means_by_group = df.groupby(DEPARTMENT, sort=False)[SCORE].mean()
# Hollow rings (CSS below) leave the points beneath each mean readable
chart.add(
    "Group Mean (ring)",
    [
        {"value": (i + 1, float(m)), "label": str(g), "formatter": lambda pt: f"{pt[1]:.1f}"}
        for i, (g, m) in enumerate(means_by_group.items())
    ],
    dots_size=22,
)

# x-axis category labels
chart.x_labels = [{"value": i + 1, "label": str(g)} for i, g in enumerate(groups)]

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
