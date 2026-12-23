"""anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os

import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_reverse,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MARKER_SHAPES = ["o", "s", "D", "^", "v", "p", "h", "X"]

# Constants: the semantic differential rating scale
SCALE_MIN = 1
SCALE_MAX = 7
NEUTRAL = 4

# Columns: set these to your table's column names
ITEM_ORDER = "Row"  # role: item_order
LEFT_POLE = "Low end (1)"  # role: left_pole
RIGHT_POLE = "High end (7)"  # role: right_pole
RESERVE = "Nature reserve"  # role: group
MEAN_RATING = "Mean visitor rating (1 = left word, 7 = right word)"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("ratings.csv")
pairs = [
    ("crowded", "secluded"),
    ("noisy", "tranquil"),
    ("tame", "wild"),
    ("degraded", "pristine"),
    ("barren", "biodiverse"),
    ("dull", "scenic"),
    ("hard to reach", "accessible"),
    ("unsafe", "safe"),
    ("poorly kept", "well kept"),
    ("forgettable", "memorable"),
]
ratings = {
    "Harrow Fen Wetlands": [3.1, 4.2, 3.6, 4.4, 5.9, 4.3, 6.1, 6.0, 5.6, 4.5],
    "Caldmoor Highlands": [6.3, 6.4, 6.2, 5.8, 4.1, 6.5, 2.2, 4.0, 3.9, 6.1],
    "Tessel Bay Marine Park": [2.4, 3.0, 4.4, 3.7, 5.2, 5.9, 5.0, 5.4, 4.7, 5.3],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: i + 1, LEFT_POLE: left, RIGHT_POLE: right, RESERVE: reserve, MEAN_RATING: values[i]}
        for reserve, values in ratings.items()
        for i, (left, right) in enumerate(pairs)
    ]
)

# Plot: reads only df and the constants above
groups = df[RESERVE].unique().tolist()
profiles = df.sort_values(ITEM_ORDER, kind="stable").astype({MEAN_RATING: "float64"})
rows = df.drop_duplicates(ITEM_ORDER).sort_values(ITEM_ORDER)
rows = rows.assign(left_x=SCALE_MIN - 0.25, right_x=SCALE_MAX + 0.25)
longest_word = max(rows[LEFT_POLE].astype(str).str.len().max(), rows[RIGHT_POLE].astype(str).str.len().max())
word_pad = 0.35 + 0.1 * longest_word
top_row = rows[ITEM_ORDER].min()

plot = (
    ggplot(profiles, aes(x=MEAN_RATING, y=ITEM_ORDER, color=RESERVE, shape=RESERVE, group=RESERVE))
    + geom_vline(xintercept=NEUTRAL, color=INK_SOFT, linetype="dashed", size=0.6, alpha=0.6)
    + annotate(
        "text",
        x=NEUTRAL + 0.06,
        y=top_row - 0.75,
        label="neutral",
        color=INK_SOFT,
        size=8,
        fontstyle="italic",
        ha="left",
        va="bottom",
    )
    + geom_text(
        aes(x="left_x", y=ITEM_ORDER, label=LEFT_POLE), data=rows, inherit_aes=False, ha="right", color=INK, size=9
    )
    + geom_text(
        aes(x="right_x", y=ITEM_ORDER, label=RIGHT_POLE), data=rows, inherit_aes=False, ha="left", color=INK, size=9
    )
    + geom_path(size=1.0, alpha=0.9)
    + geom_point(size=3.6, fill=None, stroke=0.6)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups, name=RESERVE)
    + scale_shape_manual(values=MARKER_SHAPES, limits=groups, name=RESERVE)
    + scale_x_continuous(
        breaks=list(range(SCALE_MIN, SCALE_MAX + 1)), limits=(SCALE_MIN - word_pad, SCALE_MAX + word_pad), expand=(0, 0)
    )
    + scale_y_reverse(breaks=rows[ITEM_ORDER].tolist(), expand=(0, 0.45))
    + labs(
        title="profile-semantic-differential · python · plotnine · anyplot.ai",
        subtitle="Visitor image of three nature reserves: mean rating on each word pair",
        x=MEAN_RATING,
        y="",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.08),
        panel_grid_minor=element_blank(),
        text=element_text(size=7, color=INK),
        axis_title_x=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_ticks=element_blank(),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        plot_subtitle=element_text(size=9, color=INK_SOFT),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
