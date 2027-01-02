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
GRID = "#E2DFD2" if THEME == "light" else "#3A3933"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NULL_EFFECT = 0  # no difference between fly-ash concrete and the reference mix
Z_95 = 1.96  # 95% confidence interval
UNIT = "MPa"
TITLE = "Fly Ash and Concrete Strength · forest-basic · python · pygal · anyplot.ai"
LINE_WIDTH = 12  # interval lines and the null line
MIN_RADIUS = 14  # a marker is at least as wide as two interval lines (2 * r > 2 * LINE_WIDTH / 2)

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Mean difference in compressive strength"  # role: effect_size
CI_LOWER = "CI lower"  # role: ci_lower
CI_UPPER = "CI upper"  # role: ci_upper
WEIGHT = "Weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
df = pd.DataFrame(
    {
        STUDY: [
            "Dovrin Lab 2020",
            "Hallowell Lab 2020",
            "Brannock Lab 2021",
            "Tamsin Lab 2021",
            "Oskerry Lab 2022",
            "Velmoor Lab 2022",
            "Pendrake Lab 2023",
        ],
        EFFECT: [-3.1, -6.4, -4.8, -1.8, -5.2, -3.9, -4.4],
        CI_LOWER: [-4.6, -8.5, -5.6, -3.5, -6.3, -4.6, -5.7],
        CI_UPPER: [-1.6, -4.3, -4.0, -0.1, -4.1, -3.2, -3.1],
    }
)
# Percent weights follow from the interval widths: inverse variance, so the narrowest interval weighs most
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
    colors=(IMPRINT_PALETTE[0],) * (n + 1) + (INK_SOFT, IMPRINT_PALETTE[2]),
    title_font_size=38,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=36,
    value_font_size=30,
    tooltip_font_size=40,
    stroke_width=3,
    opacity="1",
    stroke_opacity="1",
    dot_opacity="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title=TITLE,
    x_title=f"{EFFECT} ({UNIT}, 95% CI)",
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
        "inline:.axis.x .guides .line { stroke-width: 3px; }",
        f"inline:.series .line {{ stroke-width: {LINE_WIDTH}px !important; }}",
        "inline:.series.serie-9 .line { stroke-width: 5px !important; }",
    ],
)

# Study rows from the top; the pooled row sits at y = 0 below them
rows = [(n - i, row) for i, row in enumerate(df.itertuples(index=False))]


def tip(name, effect, lo, hi):
    """Hover text: name, effect in MPa and interval."""
    return {"label": name, "formatter": lambda _p: f"{effect:.1f} {UNIT} [{lo:.1f}, {hi:.1f}]"}


# Confidence intervals: one two-point series per study, invisible hover dots at both ends
for y, row in rows:
    hover = tip(row[0], row[1], row[2], row[3])
    ends = [{"value": (row[2], y), "node": {"r": MIN_RADIUS, "opacity": 0}, **hover}]
    ends += [{"value": (row[3], y), "node": {"r": MIN_RADIUS, "opacity": 0}, **hover}]
    chart.add(row[0], ends, stroke=True, show_dots=True, stroke_style={"width": LINE_WIDTH})

# Effect estimates: marker area proportional to study weight, never smaller than the floor
max_weight = df[WEIGHT].max()
points = [
    {
        "value": (row[1], y),
        "node": {"r": max(MIN_RADIUS, 34 * (row[4] / max_weight) ** 0.5)},
        **tip(row[0], row[1], row[2], row[3]),
    }
    for y, row in rows
]
chart.add("Effect", points, stroke=False)

# Null reference line through every row including the pooled one, ending inside the plot
chart.add(
    "Null",
    [(NULL_EFFECT, -0.6), (NULL_EFFECT, n + 0.6)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": LINE_WIDTH, "dasharray": "28, 16"},
)

# Pooled diamond, opaque; its corners answer the hover with the pooled result
pooled_hover = tip("Pooled", pooled, pooled_lo, pooled_hi)
corners = [(pooled_lo, 0), (pooled, 0.4), (pooled_hi, 0), (pooled, -0.4)]
diamond = [{"value": xy, "node": {"r": 30, "opacity": 0}, **pooled_hover} for xy in corners]
diamond.append({"value": corners[0], "node": {"r": 0, "opacity": 0}, **pooled_hover})
chart.add("Pooled", diamond, stroke=True, fill=True, show_dots=True, stroke_style={"width": 5})

chart.y_labels = [{"value": y, "label": f"{row[0]}  [{row[2]:.1f}, {row[3]:.1f}]"} for y, row in rows] + [
    {"value": 0, "label": f"Pooled  [{pooled_lo:.1f}, {pooled_hi:.1f}]"}
]

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
