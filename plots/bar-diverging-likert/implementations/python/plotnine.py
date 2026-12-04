""" anyplot.ai
bar-diverging-likert: Likert Scale Diverging Bar Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import sys


# Remove the script directory from sys.path so the plotnine package isn't shadowed by this file
if sys.path and sys.path[0] in ("", "."):
    sys.path.pop(0)
sys.path = [p for p in sys.path if not p.endswith("/implementations/python")]

import os

import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_text,
    geom_vline,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, canonical order (the Likert ramp below is built from its red and blue poles)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_LABEL_PCT = 10  # segments narrower than this share stay unlabeled
RED_POLE, BLUE_POLE = IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]
DIV_MID_MARKS = "#6B6A63" if THEME == "light" else "#686762"  # imprint_div midpoint for marks

# Columns: set these to your table's column names
QUESTION = "Question"  # role: question
STRONGLY_DISAGREE = "Strongly Disagree"  # role: strongly_disagree
DISAGREE = "Disagree"  # role: disagree
NEUTRAL = "Neutral"  # role: neutral
AGREE = "Agree"  # role: agree
STRONGLY_AGREE = "Strongly Agree"  # role: strongly_agree

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
# Employee engagement survey, percentage of responses per question (each row sums to 100)
df = pd.DataFrame(
    {
        QUESTION: [
            "Team collaboration",
            "Workplace environment",
            "Job security",
            "Company culture",
            "Career growth",
            "Training & development",
            "Work-life balance",
            "Management communication",
            "Recognition & rewards",
            "Compensation & benefits",
        ],
        STRONGLY_DISAGREE: [3, 4, 6, 7, 5, 10, 8, 12, 14, 20],
        DISAGREE: [7, 8, 10, 12, 10, 15, 12, 18, 16, 25],
        NEUTRAL: [12, 14, 16, 15, 15, 18, 18, 20, 18, 20],
        AGREE: [42, 38, 38, 36, 40, 32, 35, 30, 30, 22],
        STRONGLY_AGREE: [36, 36, 30, 30, 30, 25, 27, 20, 22, 13],
    }
)

# Plot: reads only df and the constants above
LEVELS = [STRONGLY_DISAGREE, DISAGREE, NEUTRAL, AGREE, STRONGLY_AGREE]  # scale order, left to right
RESPONSE, PCT = "Response", "pct"
XMIN, XMAX, YMIN, YMAX, YPOS, LABEL_X, LABEL = "xmin", "xmax", "ymin", "ymax", "ypos", "label_x", "label"

# Likert ramp: red pole -> muted midpoint -> blue pole, piecewise linear in RGB; poles identical in both themes
red, mid, blue = ([int(h[i : i + 2], 16) for i in (1, 3, 5)] for h in (RED_POLE, DIV_MID_MARKS, BLUE_POLE))


def mix(a, b, t):
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b, strict=True))


ramp = [mix(red, mid, 0), mix(red, mid, 0.5), mix(mid, mid, 0), mix(mid, blue, 0.5), mix(mid, blue, 1)]
fill_colors = dict(zip(LEVELS, ramp, strict=True))
label_colors = dict.fromkeys(LEVELS, "white")  # every fill is dark enough for white text in both themes

# Sort ascending by net agreement: the most agreed question ends up on top, the net-negative one at the bottom
net = df[AGREE] + df[STRONGLY_AGREE] - df[DISAGREE] - df[STRONGLY_DISAGREE]
table = df.loc[net.sort_values(kind="stable").index].reset_index(drop=True)

# Long form with cumulative extents; the neutral segment is centred on zero (shared midpoint)
long_df = table.melt(id_vars=[QUESTION], value_vars=LEVELS, var_name=RESPONSE, value_name=PCT)
long_df[RESPONSE] = pd.Categorical(long_df[RESPONSE], categories=LEVELS, ordered=True)
long_df = long_df.sort_values([QUESTION, RESPONSE]).reset_index(drop=True)
offset = (table[STRONGLY_DISAGREE] + table[DISAGREE] + table[NEUTRAL] / 2).set_axis(table[QUESTION])
long_df[XMAX] = long_df.groupby(QUESTION, observed=True)[PCT].cumsum() - long_df[QUESTION].map(offset)
long_df[XMIN] = long_df[XMAX] - long_df[PCT]

# Horizontal bar geometry: one row per question
bar_height = 0.7
y_map = {q: i for i, q in enumerate(table[QUESTION])}
long_df[YPOS] = long_df[QUESTION].map(y_map)
long_df[YMIN] = long_df[YPOS] - bar_height / 2
long_df[YMAX] = long_df[YPOS] + bar_height / 2
long_df[LABEL_X] = (long_df[XMIN] + long_df[XMAX]) / 2
long_df[LABEL] = [f"{v}%" if v >= MIN_LABEL_PCT else "" for v in long_df[PCT]]

n_rows = len(table)
title = "bar-diverging-likert · python · plotnine · anyplot.ai"

plot = (
    ggplot(long_df)
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.8)
    + geom_rect(aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=RESPONSE))
    + geom_text(aes(x=LABEL_X, y=YPOS, label=LABEL, color=RESPONSE), size=7, fontweight="bold", show_legend=False)
    + scale_fill_manual(values=fill_colors, breaks=LEVELS)
    + scale_color_manual(values=label_colors, breaks=LEVELS)
    + scale_y_continuous(breaks=list(range(n_rows)), labels=table[QUESTION].tolist(), limits=(-0.5, n_rows + 0.2))
    + scale_x_continuous(labels=lambda ticks: [f"{abs(int(v))}%" for v in ticks], expand=(0.02, 2))
    + annotate(
        "text", x=-1, y=n_rows - 0.1, label="← Disagree", size=7, color=INK_MUTED, fontstyle="italic", ha="right"
    )
    + annotate("text", x=1, y=n_rows - 0.1, label="Agree →", size=7, color=INK_MUTED, fontstyle="italic", ha="left")
    + labs(x="Percentage of Responses", y="", title=title, fill=RESPONSE)
    + guides(fill=guide_legend(nrow=1))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.15),
        text=element_text(size=7),
        axis_title=element_text(size=10, color=INK),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK, ha="center"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_position="bottom",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
