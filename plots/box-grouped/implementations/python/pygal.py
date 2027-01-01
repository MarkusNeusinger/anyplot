""" anyplot.ai
box-grouped: Grouped Box Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
ARM = "Treatment Arm"  # role: category
AGE_GROUP = "Age group"  # role: subcategory
IMPROVEMENT = "Symptom Improvement Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("trial.csv")
np.random.seed(42)
treatment_arms = ["Placebo", "Low Dose", "High Dose"]
age_groups = ["Under 40", "40-59", "60+"]
# (mean, sd) of the improvement score per treatment arm and age group
profiles = {
    "Placebo": [(18, 9), (15, 9), (12, 8)],
    "Low Dose": [(42, 11), (37, 11), (30, 10)],
    "High Dose": [(68, 10), (60, 10), (50, 12)],
}
# Non-responders and exceptional responders, to show the outlier points
extras = {("Placebo", "Under 40"): [-8, 45], ("Low Dose", "60+"): [-2, 62], ("High Dose", "40-59"): [25, 92]}
rows = []
for arm in treatment_arms:
    for group, (mean, sd) in zip(age_groups, profiles[arm], strict=True):
        scores = np.append(np.random.normal(mean, sd, 60), extras.get((arm, group), []))
        rows += [(arm, group, score) for score in scores]
df = pd.DataFrame(rows, columns=[ARM, AGE_GROUP, IMPROVEMENT])

# Plot: reads only df and the constants above
groups = df[AGE_GROUP].unique().tolist()
arms = df[ARM].unique().tolist()
low = math.floor(df[IMPROVEMENT].min() / 10) * 10 - 5
high = math.ceil(df[IMPROVEMENT].max() / 10) * 10

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[i] for _ in arms for i in range(len(groups))),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    opacity=0.97,
    opacity_hover=1.0,
    stroke_width=2.5,
)

chart = pygal.Box(
    width=3200,
    height=1800,
    style=custom_style,
    title="box-grouped · python · pygal · anyplot.ai",
    x_title=ARM,
    y_title=IMPROVEMENT,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(groups),
    legend_box_size=28,
    truncate_legend=-1,
    truncate_label=-1,
    show_y_guides=True,
    show_x_guides=False,
    margin=60,
    box_mode="tukey",
    x_label_rotation=0,
    range=(low, high),
    y_labels=list(range(math.ceil(low / 10) * 10, high + 1, 10)),
    dots_size=9,
    css=[
        "file://style.css",
        "file://graph.css",
        # Outlier points: pygal draws them as small, faint circles; make them solid, in the group's color
        f"inline:.box circle.subtle-fill {{ r: 12px !important; fill-opacity: 1 !important; "
        f"stroke-opacity: 1 !important; stroke: {PAGE_BG} !important; stroke-width: 2px !important; }}",
    ],
)


def box_tooltip(_, serie, arm="", group=""):
    """Hover text of one box: rounded statistics instead of pygal's raw value lines."""
    lo, wlo, q1, med, q3, whi, hi = serie.points
    text = f"{arm}, {group}: median {med:.1f}, IQR {q1:.1f} to {q3:.1f}, whiskers {wlo:.1f} to {whi:.1f} points"
    if serie.outliers:
        text += "; outliers " + ", ".join(f"{o:.1f}" for o in serie.outliers)
    return text


# One box per arm and age group; only the first box of each age group is named in the legend
for arm in arms:
    for group in groups:
        values = df[(df[ARM] == arm) & (df[AGE_GROUP] == group)][IMPROVEMENT].dropna().astype(float).tolist()
        chart.add(
            group if arm == arms[0] else None,
            values,
            formatter=lambda _, serie, arm=arm, group=group: box_tooltip(_, serie, arm, group),
        )

# Each arm's name sits under the middle box of its cluster
chart.x_labels = [arm if i == len(groups) // 2 else "" for arm in arms for i in range(len(groups))]

chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
