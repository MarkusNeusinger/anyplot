""" anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_reverse,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.12)" if THEME == "light" else "rgba(240,239,232,0.12)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SHAPES = [21, 22, 24, 23, 25, 21, 22, 24]  # filled shapes, so each group keeps its own glyph where markers meet

# Constants
SCALE_MIN, SCALE_MAX = 1, 7  # the semantic differential's seven scale points
NEUTRAL = (SCALE_MIN + SCALE_MAX) / 2
POLE_GAP = 0.3  # distance of the pole words from the scale ends, in scale points

# Columns: set these to your table's column names
ITEM_ORDER = "Item order"  # role: item_order
LEFT_POLE = "Left pole"  # role: left_pole
RIGHT_POLE = "Right pole"  # role: right_pole
CLINIC = "Clinic"  # role: group
MEAN_RATING = "Mean rating (1 to 7)"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("patient_survey.csv")
pairs = [
    ("cold", "warm"),
    ("rushed", "unhurried"),
    ("confusing", "clear"),
    ("crowded", "calm"),
    ("outdated", "modern"),
    ("unfriendly", "friendly"),
    ("slow", "prompt"),
    ("untidy", "spotless"),
    ("impersonal", "personal"),
    ("doubtful", "trustworthy"),
]
ratings = {
    "Quillfeather Health Centre": [5.8, 5.2, 5.5, 4.6, 3.4, 6.1, 3.9, 5.0, 5.7, 6.0],
    "Brindlemoor Clinic": [3.6, 2.8, 4.9, 2.5, 6.2, 3.9, 5.6, 6.3, 3.1, 5.2],
    "Zanthorpe Medical Practice": [4.4, 4.1, 3.2, 5.3, 4.6, 4.9, 4.2, 4.7, 4.5, 4.3],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: i + 1, LEFT_POLE: left, RIGHT_POLE: right, CLINIC: clinic, MEAN_RATING: values[i]}
        for clinic, values in ratings.items()
        for i, (left, right) in enumerate(pairs)
    ]
)

# Plot: reads only df and the constants above
profiles = df.sort_values([CLINIC, ITEM_ORDER], kind="stable")
groups = list(df[CLINIC].drop_duplicates())
rows = df.drop_duplicates(ITEM_ORDER).sort_values(ITEM_ORDER)
top_row = rows[ITEM_ORDER].min()

title = "Patient View of Three Clinics · profile-semantic-differential · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

plot = (
    ggplot(profiles, aes(x=MEAN_RATING, y=ITEM_ORDER))
    + geom_segment(
        x=NEUTRAL,
        xend=NEUTRAL,
        y=top_row - 0.5,
        yend=rows[ITEM_ORDER].max() + 0.5,
        color=INK_MUTED,
        size=0.6,
        alpha=0.7,
        linetype="dashed",
    )
    + geom_text(x=NEUTRAL, y=top_row - 0.75, label="neutral", size=5.5, color=INK_MUTED, fontface="italic")
    + geom_segment(aes(y=ITEM_ORDER, yend=ITEM_ORDER), data=rows, x=SCALE_MIN, xend=SCALE_MAX, color=GRID, size=0.6)
    + geom_path(aes(color=CLINIC, group=CLINIC), size=1.4, alpha=0.9)
    + geom_point(aes(fill=CLINIC, shape=CLINIC), size=6, color=PAGE_BG, stroke=1.2)
    + geom_text(aes(y=ITEM_ORDER, label=LEFT_POLE), data=rows, x=SCALE_MIN - POLE_GAP, hjust=1, size=6.5, color=INK)
    + geom_text(aes(y=ITEM_ORDER, label=RIGHT_POLE), data=rows, x=SCALE_MAX + POLE_GAP, hjust=0, size=6.5, color=INK)
    + scale_color_manual(values=IMPRINT_PALETTE, breaks=groups, name=CLINIC)
    + scale_fill_manual(values=IMPRINT_PALETTE, breaks=groups, name=CLINIC)
    + scale_shape_manual(values=SHAPES, breaks=groups, name=CLINIC)
    + scale_x_continuous(
        breaks=list(range(SCALE_MIN, SCALE_MAX + 1)), limits=[SCALE_MIN - 1.6, SCALE_MAX + 1.6], expand=[0, 0]
    )
    + scale_y_reverse(limits=[rows[ITEM_ORDER].max() + 0.5, top_row - 1.1], expand=[0, 0])
    + labs(title=title, x=MEAN_RATING, y="")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_line(color=GRID, size=0.4),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_y=element_blank(),
        axis_line_x=element_blank(),
        axis_text_y=element_blank(),
        axis_ticks_y=element_blank(),
        axis_ticks_x=element_blank(),
        axis_title_y=element_blank(),
        axis_title_x=element_text(size=12, color=INK),
        axis_text_x=element_text(size=11, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, size=0),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=11, color=INK_SOFT),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
