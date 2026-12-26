""" anyplot.ai
raincloud-basic: Basic Raincloud Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_flip,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_boxplot,
    geom_jitter,
    geom_violin,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    stage,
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


# Imprint sequential ramp for marks (position, hex), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
AGE_CLASS = "Age class"  # role: category
FINISH_TIME = "Finish time (minutes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("finish_times.csv")
# Invented finish times of a ten-kilometer run: right-skewed, older classes slower and more spread
rng = np.random.default_rng(876)
classes = [
    ("Under 30", 90, 47, 0.45),
    ("30 to 44", 180, 51, 0.5),
    ("45 to 59", 125, 55, 0.52),
    ("60 and over", 45, 65, 0.45),
]
labels, times = [], []
for name, runners, median, spread in classes:
    drawn = []
    while len(drawn) < runners:
        minutes = 33 + np.exp(np.log(median - 33) + spread * rng.standard_normal())
        if 34 <= minutes <= 99:
            drawn.append(round(minutes, 1))
    labels += [name] * runners
    times += drawn

df = pd.DataFrame({AGE_CLASS: labels, FINISH_TIME: times})

# Plot — horizontal raincloud via coord_flip
# Pre-flip: x=class (categorical), y=value. After flip: classes on y, values on x.
groups = df[AGE_CLASS].unique().tolist()

# One color per class: even steps along the marks ramp, interpolated channel by channel
ramp_pos = [p for p, _ in SEQ_MARKS]
ramp_rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for _, c in SEQ_MARKS])
steps = np.linspace(0, 1, len(groups))
class_colors = ["#" + "".join(f"{round(np.interp(t, ramp_pos, ramp_rgb[:, k])):02X}" for k in range(3)) for t in steps]

plot = (
    ggplot(df, aes(x=AGE_CLASS, y=FINISH_TIME, fill=AGE_CLASS, color=AGE_CLASS))
    # Cloud (half-violin) — style="right" extends positive x = upward after flip; about half a row tall
    + geom_violin(
        aes(x=stage(AGE_CLASS, after_scale="x+0.07")),
        style="right",
        trim=True,
        scale="width",
        width=1.0,
        size=0.3,
        alpha=0.78,
        show_legend=False,
    )
    # Boxplot — centered on category baseline, theme-adaptive fill/edge
    + geom_boxplot(width=0.07, outlier_shape="", fill=ELEVATED_BG, color=INK, size=0.5, alpha=0.95, show_legend=False)
    # Rain (jittered points) — nudged negative x = downward after flip, clear gap below the box
    + geom_jitter(
        aes(x=stage(AGE_CLASS, after_scale="x-0.17")), width=0.05, height=0, size=1.1, alpha=0.6, show_legend=False
    )
    + scale_fill_manual(values=class_colors, limits=groups)
    + scale_color_manual(values=class_colors, limits=groups)
    # First class on top after coord_flip; padding just fits the top cloud and the bottom rain
    + scale_x_discrete(limits=groups[::-1], expand=(0, -0.15, 0, 0.16))
    + scale_y_continuous(expand=(0.03, 0, 0.03, 0))
    + coord_flip()
    + labs(title="raincloud-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=14, color=INK),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.15),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="none",
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
