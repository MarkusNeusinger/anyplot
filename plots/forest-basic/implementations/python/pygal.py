"""anyplot.ai
forest-basic: Meta-Analysis Forest Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import math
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
GRID = "#D3D0C4" if THEME == "light" else "#3A3935"  # pale gridlines

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NULL_EFFECT = 0  # no difference between fly-ash and plain concrete
Z_95 = 1.96  # 95% confidence interval

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Mean difference in compressive strength (MPa)"  # role: effect_size
CI_LOWER = "CI lower"  # role: ci_lower
CI_UPPER = "CI upper"  # role: ci_upper
WEIGHT = "Weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("labs.csv")
df = pd.DataFrame(
    {
        STUDY: [
            "Dovrin Lab 2023",
            "Kelvane Lab 2023",
            "Orsett Lab 2022",
            "Veyra Lab 2022",
            "Tamsin Lab 2021",
            "Brannock Lab 2021",
            "Pellor Lab 2020",
        ],
        EFFECT: [-3.1, -4.4, -1.8, -5.0, -6.4, -2.7, -4.1],
        CI_LOWER: [-3.9, -5.7, -3.3, -6.1, -8.8, -4.8, -5.8],
        CI_UPPER: [-2.3, -3.1, -0.3, -3.9, -4.0, -0.6, -2.4],
    }
)
# Percent weights follow from the interval widths (inverse variance)
df[WEIGHT] = 100 / ((df[CI_UPPER] - df[CI_LOWER]) ** 2) / (1 / (df[CI_UPPER] - df[CI_LOWER]) ** 2).sum()

# Plot: reads only df and the constants above
n = len(df)

# Pooled estimate by inverse-variance weighting
inv_var = 1 / ((df[CI_UPPER] - df[CI_LOWER]) / (2 * Z_95)) ** 2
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
    colors=(IMPRINT_PALETTE[0],) * n + (INK_SOFT, IMPRINT_PALETTE[2]),
    title_font_size=62,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=36,
    value_font_size=30,
    tooltip_font_size=40,
    stroke_width=12,
    opacity="1",
    stroke_opacity="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title="Fly Ash and Concrete Strength · forest-basic · python · pygal · anyplot.ai",
    x_title=f"{EFFECT.split(' (')[0]} ({EFFECT.split('(')[1][:-1]}, 95% CI)",
    style=custom_style,
    show_legend=False,
    stroke=False,
    show_y_guides=False,
    show_x_guides=True,
    range=(-1, n + 1),
    xrange=(x_min, x_max),
    margin=60,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.serie-{n} .line {{ stroke-width: 8px; }} .serie-{n + 1} .line {{ stroke-width: 5px; }}",
    ],
    x_labels=list(range(math.floor(x_min) + 1, math.ceil(x_max) + 1)),
)

# Study rows from the top; the pooled row sits at y = 0 below them
rows = [(n - i, row) for i, row in enumerate(df.itertuples(index=False))]
max_weight = df[WEIGHT].max()


def hover(name, effect, lo, hi):
    return f"{name}: {effect:.2f} MPa, 95% CI [{lo:.2f}, {hi:.2f}]"


# One series per study: interval line with the effect marker (area proportional to weight) in its middle
for y, row in rows:
    name, effect, lo, hi, weight = row
    text = hover(name, effect, lo, hi)
    chart.add(
        name,
        [
            {"value": (lo, y), "node": {"r": 6}},
            {"value": (effect, y), "node": {"r": 22 * (weight / max_weight) ** 0.5}},
            {"value": (hi, y), "node": {"r": 6}},
        ],
        stroke=True,
        formatter=lambda _, t=text: t,
    )

# Null reference line through every row including the pooled one
chart.add(
    "Null",
    [(NULL_EFFECT, -0.7), (NULL_EFFECT, n + 0.7)],
    stroke=True,
    show_dots=False,
    stroke_style={"dasharray": "14, 8"},
)

# Pooled diamond, opaque; its dots carry the hover text
pooled_text = hover("Pooled estimate", pooled, pooled_lo, pooled_hi)
chart.add(
    "Pooled estimate",
    [(pooled_lo, 0), (pooled, 0.4), (pooled_hi, 0), (pooled, -0.4), (pooled_lo, 0)],
    stroke=True,
    fill=True,
    dots_size=6,
    formatter=lambda _: pooled_text,
)

chart.y_labels = [{"value": y, "label": f"{row[0]}  [{row[2]:.2f}, {row[3]:.2f}]"} for y, row in rows] + [
    {"value": 0, "label": f"Pooled  [{pooled_lo:.2f}, {pooled_hi:.2f}]"}
]

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
