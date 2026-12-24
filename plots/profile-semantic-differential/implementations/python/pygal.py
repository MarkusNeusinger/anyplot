"""anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
SCALE_MIN, SCALE_MAX = 1, 7  # the seven points of the semantic differential scale
NEUTRAL = (SCALE_MIN + SCALE_MAX) // 2
NEUTRAL_LABEL = f"{NEUTRAL} · neutral"

# Columns: set these to your table's column names
ITEM_ORDER = "Item order"  # role: item_order
LEFT_POLE = "Left pole"  # role: left_pole
RIGHT_POLE = "Right pole"  # role: right_pole
COURSE_FORMAT = "Course format"  # role: group
MEAN_RATING = "Mean rating (1 to 7)"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("ratings.csv")
word_pairs = [
    ("boring", "engaging"),
    ("confusing", "clear"),
    ("passive", "active"),
    ("impersonal", "personal"),
    ("rigid", "flexible"),
    ("stressful", "relaxed"),
    ("outdated", "modern"),
    ("isolating", "collaborative"),
    ("superficial", "in-depth"),
    ("unfair grading", "fair grading"),
]
ratings = {
    "Lecture hall": [3.4, 5.2, 2.3, 2.6, 2.4, 4.4, 3.1, 2.7, 4.6, 5.0],
    "Flipped classroom": [5.6, 4.9, 6.1, 5.3, 4.1, 3.6, 5.8, 6.0, 5.1, 4.8],
    "Online self-paced": [3.9, 4.1, 3.4, 2.1, 6.4, 5.6, 5.4, 1.9, 3.8, 5.1],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: i + 1, LEFT_POLE: left, RIGHT_POLE: right, COURSE_FORMAT: course, MEAN_RATING: values[i]}
        for course, values in ratings.items()
        for i, (left, right) in enumerate(word_pairs)
    ]
)

# Plot: rows run top to bottom in item order, so the first pair sits at the highest y
pairs = df.drop_duplicates(ITEM_ORDER).sort_values(ITEM_ORDER)
n_pairs = len(pairs)
row_y = {order: n_pairs - i for i, order in enumerate(pairs[ITEM_ORDER])}
left_word = {n_pairs - i: word for i, word in enumerate(pairs[LEFT_POLE].astype(str))}
right_word = {n_pairs - i: word for i, word in enumerate(pairs[RIGHT_POLE].astype(str))}
table = df.pivot_table(index=ITEM_ORDER, columns=COURSE_FORMAT, values=MEAN_RATING, sort=False).reindex(
    pairs[ITEM_ORDER]
)
n_groups = len(table.columns)

title = "Student Image of Course Formats · profile-semantic-differential · python · pygal · anyplot.ai"
title_size = max(44, round(66 * min(1.0, 67 / len(title))))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=RULE,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="0",
    major_guide_stroke_dasharray="14,10",
    colors=IMPRINT_PALETTE,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    opacity="1",
    opacity_hover="1",
    stroke_width=5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=MEAN_RATING,
    show_x_guides=True,
    show_y_guides=True,
    range=(0.5, n_pairs + 0.5),
    secondary_range=(1, n_pairs),
    xrange=(SCALE_MIN - 0.15, SCALE_MAX + 0.15),
    x_labels=[
        {"value": point, "label": NEUTRAL_LABEL if point == NEUTRAL else str(point)}
        for point in range(SCALE_MIN, SCALE_MAX + 1)
    ],
    x_labels_major=[NEUTRAL_LABEL],
    show_minor_x_labels=True,
    y_labels=[{"value": y, "label": left_word[y]} for y in sorted(left_word)],
    y_labels_major=[0],  # rows sit at 1..n, so no row label is drawn as major
    value_formatter=lambda y: right_word.get(round(y), ""),
    formatter=lambda point: f"{point[0]:.1f}",
    x_value_formatter=lambda x: f"{x:g}",
    legend_at_bottom=True,
    legend_at_bottom_columns=n_groups,
    legend_box_size=36,
    truncate_label=-1,
    truncate_legend=-1,
    margin_top=50,
    margin_bottom=50,
    margin_left=60,
    margin_right=60,
    spacing=40,
)

# Groups after the first sit on the secondary axis, whose range spans the same rows,
# so the right-hand axis labels each row with its right-pole word.
# Decreasing marker sizes keep coinciding markers of different groups visible.
# A point carries its word pair as its label, so the tooltip names both words, the format and the rating.
for i, course in enumerate(table.columns):
    points = [
        None
        if pd.isna(rating)
        else {
            "value": (float(rating), row_y[order]),
            "label": f"{left_word[row_y[order]]} ↔ {right_word[row_y[order]]}",
        }
        for order, rating in table[course].items()
    ]
    chart.add(str(course), points, secondary=i > 0, dots_size=max(8, 26 - 7 * i), allow_interruptions=True)


# Lower the x tick labels so they clear the axis line (pygal places them 5 px below it; CSS offsets
# do not reach the cairosvg PNG)
TICK_GAP = 26


def lower_x_labels(root):
    for axis in root.iter("g"):
        if axis.get("class", "").startswith("axis x"):
            for text in axis.iter("text"):
                text.set("y", str(float(text.get("y")) + TICK_GAP))
    return root


chart.add_xml_filter(lower_x_labels)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
