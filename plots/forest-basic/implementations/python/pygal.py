"""anyplot.ai
forest-basic: Meta-Analysis Forest Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#D8D7D0" if THEME == "light" else "#3A3A36"  # ink at 15 % over the page

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NULL_EFFECT = 0  # no difference between fly-ash and plain concrete
Z_95 = 1.96  # 95% confidence interval

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Mean difference in strength"  # role: effect_size
UNIT = "MPa"  # unit of the effect
CI_LOWER = "CI lower"  # role: ci_lower
CI_UPPER = "CI upper"  # role: ci_upper
WEIGHT = "Weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
df = pd.DataFrame(
    {
        STUDY: [
            "Dovrin Lab 2020",
            "Halvane Lab 2020",
            "Ostrel Lab 2021",
            "Brennick Lab 2021",
            "Tavolar Lab 2022",
            "Marrowby Lab 2022",
            "Quillon Lab 2023",
        ],
        EFFECT: [-4.1, -2.9, -5.3, -1.8, -6.4, -3.6, -4.7],
        CI_LOWER: [-6.5, -5.7, -6.9, -4.8, -8.4, -4.6, -6.1],
        CI_UPPER: [-1.7, -0.1, -3.7, 1.2, -4.4, -2.6, -3.3],
    }
)
# Inverse-variance weights in percent: narrower intervals weigh more
df[WEIGHT] = 100 * (1 / (df[CI_UPPER] - df[CI_LOWER]) ** 2) / (1 / (df[CI_UPPER] - df[CI_LOWER]) ** 2).sum()

# Plot: reads only df and the constants above
n = len(df)

# Pooled estimate by inverse-variance weighting
se = (df[CI_UPPER] - df[CI_LOWER]) / (2 * Z_95)
inv_var = 1 / se**2
pooled = (df[EFFECT] * inv_var).sum() / inv_var.sum()
pooled_se = inv_var.sum() ** -0.5
pooled_lo, pooled_hi = pooled - Z_95 * pooled_se, pooled + Z_95 * pooled_se

# Axis range with padding around every interval and the null line
span = max(df[CI_UPPER].max(), NULL_EFFECT) - min(df[CI_LOWER].min(), NULL_EFFECT)
x_min = min(df[CI_LOWER].min(), NULL_EFFECT) - 0.04 * span
x_max = max(df[CI_UPPER].max(), NULL_EFFECT) + 0.04 * span

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
    colors=(IMPRINT_PALETTE[0],) * (n + 1) + (INK_SOFT, IMPRINT_PALETTE[2], IMPRINT_PALETTE[2]),
    title_font_size=66,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=36,
    value_font_size=30,
    tooltip_font_size=40,
    stroke_width=12,
    stroke_opacity="1",
    opacity="1",
    dot_opacity="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title="Fly Ash in Concrete · forest-basic · python · pygal · anyplot.ai",
    x_title=f"{EFFECT} ({UNIT}, 95% CI)",
    style=custom_style,
    show_legend=False,
    stroke=False,
    show_y_guides=False,
    show_x_guides=True,
    range=(-0.9, n + 0.9),
    xrange=(x_min, x_max),
    margin=60,
)

# Study rows from the top; the pooled row sits at y = 0 below them
rows = [(n - i, row) for i, row in enumerate(df.itertuples(index=False))]

# Confidence intervals: one two-point series per study
for y, row in rows:
    chart.add(row[0], [(row[2], y), (row[3], y)], stroke=True, show_dots=False, stroke_style={"width": 12})

# Effect estimates: marker area proportional to study weight, hover names lab, effect and interval
max_weight = df[WEIGHT].max()
points = [
    {
        "value": (row[1], y),
        "node": {"r": 44 * (row[4] / max_weight) ** 0.5},
        "formatter": lambda _, row=row: f"{row[0]}: {row[1]:.1f} {UNIT} [{row[2]:.1f}, {row[3]:.1f}]",
    }
    for y, row in rows
]
chart.add("Effect", points, stroke=False)

# Null reference line through every row including the pooled one
chart.add(
    "Null",
    [(NULL_EFFECT, -0.7), (NULL_EFFECT, n + 0.7)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 8, "dasharray": "28, 16"},
)

# Pooled diamond, opaque
chart.add(
    "Pooled",
    [(pooled_lo, 0), (pooled, 0.4), (pooled_hi, 0), (pooled, -0.4), (pooled_lo, 0)],
    stroke=True,
    fill=True,
    show_dots=False,
    stroke_style={"width": 5},
)

# Invisible hover target over the diamond: the page answers with name, effect and interval
chart.add(
    "Pooled estimate",
    [
        {
            "value": (pooled, 0),
            "node": {"r": 60, "opacity": 0},
            "formatter": lambda _: f"Pooled: {pooled:.1f} {UNIT} [{pooled_lo:.1f}, {pooled_hi:.1f}]",
        }
    ],
    stroke=False,
)

chart.y_labels = [{"value": y, "label": f"{row[0]}  [{row[2]:.1f}, {row[3]:.1f}]"} for y, row in rows] + [
    {"value": 0, "label": f"Pooled  [{pooled_lo:.1f}, {pooled_hi:.1f}]"}
]

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
