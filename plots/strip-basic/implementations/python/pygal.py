"""anyplot.ai
strip-basic: Basic Strip Plot
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MEAN_COLOR = "#AE3030"  # Imprint red: semantic color of the per-category mean layer
JITTER = 0.25  # half-width of the sideways jitter, inside the spec's 0.1-0.3 range

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SATISFACTION = "Satisfaction Score (1–10)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
np.random.seed(42)
departments = ["Engineering", "Marketing", "Sales", "Support"]
n_per_department = 40
spread = {"Engineering": (7.5, 1.2), "Marketing": (6.8, 1.5), "Sales": (7.2, 1.0), "Support": (6.5, 1.8)}
df = pd.DataFrame(
    {
        DEPARTMENT: np.repeat(departments, n_per_department),
        SATISFACTION: np.concatenate(
            [np.clip(np.random.normal(*spread[d], n_per_department), 1, 10) for d in departments]
        ),
    }
)

# Plot: reads only df and the constants above
groups = list(dict.fromkeys(df[DEPARTMENT]))
rng = np.random.default_rng(7)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[: len(groups)]) + (MEAN_COLOR,),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    opacity=0.60,
    stroke_width=2.5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="strip-basic · python · pygal · anyplot.ai",
    x_title=DEPARTMENT,
    y_title=SATISFACTION,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(groups) + 1,
    show_x_guides=False,
    show_y_guides=True,
    stroke=False,
    dots_size=17,
    x_label_rotation=0,
)
chart.value_formatter = lambda y: f"{y:.1f}"

# Category labels sit at integer x positions; the empty ends pad the axis
chart.x_labels = [""] + groups + [""]
chart.xrange = (0, len(groups) + 1)

# One series per category: every observation jittered sideways around its category position
for i, group in enumerate(groups, start=1):
    values = df.loc[df[DEPARTMENT] == group, SATISFACTION]
    jitter = rng.uniform(-JITTER, JITTER, len(values))
    chart.add(
        str(group),
        [
            {"value": (float(i + j), float(v)), "label": f"{group}: {v:.1f}"}
            for j, v in zip(jitter, values, strict=True)
        ],
    )

# Per-category mean: a larger marker at the category position, no line between categories
means = df.groupby(DEPARTMENT, sort=False)[SATISFACTION].mean()
chart.add(
    "Mean",
    [{"value": (float(i), float(m)), "label": f"Mean {g}: {m:.2f}"} for i, (g, m) in enumerate(means.items(), start=1)],
    dots_size=32,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
