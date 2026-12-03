"""anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: pygal 3.1.3 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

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

# Constants
# Sentiment semantic exception (Imprint palette + anchors): a Likert response is a
# diverging polarity, so it runs green (positive) -> lime -> muted (neutral) ->
# amber (warning) -> red (negative); other component names fall back to the palette.
SEMANTIC = {
    "Strongly Agree": "#009E73",
    "Agree": "#99B314",
    "Neutral": INK_MUTED,
    "Disagree": "#DDCC77",
    "Strongly Disagree": "#AE3030",
}
LIKERT_ORDER = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
MIN_LABEL_SHARE = 7  # segments thinner than this (in %) are too short to hold a printed value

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
colors = [SEMANTIC.get(level, IMPRINT_PALETTE[i]) for i, level in enumerate(levels)]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=colors,
    font_family="'Helvetica Neue', Helvetica, Arial, sans-serif",
    title_font_size=66,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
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
    # Segments below MIN_LABEL_SHARE are shorter than value_font_size can render
    # without spilling outside their own band, so those labels are suppressed.
    value_formatter=lambda x: f"{x:.0f}%" if x >= MIN_LABEL_SHARE else "",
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
