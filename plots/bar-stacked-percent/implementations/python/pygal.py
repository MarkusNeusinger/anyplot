""" anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-26
"""

import os
from itertools import pairwise

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging marks ramp for ordered categories: brand green (agree) -> grey midpoint -> matte red (disagree)
DIV_MARKS = [(0.0, "#009E73"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#AE3030")]


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(color):
    """Relative luminance of a hex color."""
    lin = [(int(color[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Constants
LIKERT_ORDER = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
MIN_LABEL_SHARE = 7  # segments thinner than this (in %) are too short to hold a printed value
LIGHT_DIGITS = "#FAF8F1"  # printed percentages on dark fills
DARK_DIGITS = "#1A1A17"  # printed percentages on mid-tone and light fills

# Columns: set these to your table's column names
TOPIC = "Survey Topic"  # role: category
RESPONSE = "Response"  # role: component
RESPONDENTS = "Respondents"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
# Employee engagement survey, response counts per Likert level and topic, listed from
# the highest favorable share (Agree + Strongly Agree) to the lowest.
topics = [
    "Team Collaboration",
    "Management Support",
    "Communication",
    "Recognition",
    "Career Growth",
    "Work-Life Balance",
    "Job Security",
    "Compensation",
]
counts = {
    "Strongly Agree": [145, 120, 110, 100, 80, 80, 70, 60],
    "Agree": [180, 170, 155, 140, 125, 110, 100, 90],
    "Neutral": [40, 60, 70, 80, 90, 85, 95, 100],
    "Disagree": [25, 35, 45, 55, 70, 80, 85, 90],
    "Strongly Disagree": [10, 15, 20, 25, 35, 45, 50, 60],
}
df = pd.DataFrame(
    {
        TOPIC: [topic for _ in counts for topic in topics],
        RESPONSE: [level for level, values in counts.items() for _ in values],
        RESPONDENTS: [n for values in counts.values() for n in values],
    }
)

# Plot
table = df.pivot_table(index=TOPIC, columns=RESPONSE, values=RESPONDENTS, sort=False, aggfunc="sum")
levels = [level for level in LIKERT_ORDER if level in table.columns] + [
    level for level in table.columns if level not in LIKERT_ORDER
]
share = table[levels].div(table[levels].sum(axis=1), axis=0).mul(100).round(1)
colors = [ramp_color(DIV_MARKS, i / max(len(levels) - 1, 1)) for i in range(len(levels))]

value_colors = [LIGHT_DIGITS if luminance(color) < 0.2 else DARK_DIGITS for color in colors]
# Thin segments keep their hover tooltip but print no digits: hide the printed text of
# bar j of series i (pygal emits one text per bar, in table order).
hide_thin_values = " ".join(
    f".text-overlay .color-{i} text:nth-of-type({j + 1}) {{ display: none; }}"
    for i, level in enumerate(levels)
    for j, value in enumerate(share[level])
    if value < MIN_LABEL_SHARE
)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=colors,
    value_colors=value_colors,
    opacity="1",
    opacity_hover="1",
    font_family="'Helvetica Neue', Helvetica, Arial, sans-serif",
    title_font_size=66,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=44,
    stroke_width=2.5,
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="bar-stacked-percent · python · pygal · anyplot.ai",
    x_title=TOPIC,
    y_title="Respondents (%)",
    show_y_guides=True,
    show_x_guides=False,
    legend_at_bottom=True,
    print_values=True,
    print_values_position="center",
    # The formatter feeds both the printed digits and the hover tooltip, so every
    # segment gets its share; the css below hides the digits of segments too thin
    # to hold them.
    value_formatter=lambda x: f"{x:.0f}%" if x >= MIN_LABEL_SHARE else f"{x:.1f}%",
    legend_box_size=44,
    y_labels=[{"value": v, "label": f"{v}%"} for v in range(0, 101, 10)],
    css=["file://style.css", "file://graph.css", f"inline:{hide_thin_values}"],
    x_label_rotation=25,
    truncate_label=-1,
    margin=60,
    margin_bottom=90,
)

chart.x_labels = share.index.tolist()
for level in levels:
    chart.add(str(level), share[level].tolist())

chart.range = (0, 100)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
