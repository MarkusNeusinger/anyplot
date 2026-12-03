"""anyplot.ai
bar-horizontal: Horizontal Bar Chart
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import pandas as pd
from plotnine import (
    aes,
    coord_flip,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_text,
    ggplot,
    labs,
    scale_alpha_manual,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 carries the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LANGUAGE = "Programming Language"  # role: category
USERS = "Developer Usage (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {
        LANGUAGE: ["JavaScript", "Python", "Java", "TypeScript", "C#", "C++", "PHP", "Go", "Rust", "Swift"],
        USERS: [65.6, 49.3, 35.4, 34.8, 29.7, 23.0, 18.4, 14.3, 13.1, 6.6],
    }
)

# Plot: reads only df and the constants above
# Ascending order plus coord_flip puts the largest bar at the top
df = df.sort_values(USERS, ascending=True)
df[LANGUAGE] = pd.Categorical(df[LANGUAGE], categories=df[LANGUAGE], ordered=True)
df["label"] = df[USERS].map(lambda v: f"{v:.1f}%")

# Emphasis: the top-ranked bar at full opacity, the rest reduced, one hue throughout
df["highlight"] = df[USERS] == df[USERS].max()
top = df[USERS].max()

anyplot_theme = theme(
    figure_size=(8, 4.5),
    text=element_text(size=7),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor_x=element_line(color=INK, size=0.2, alpha=0.05),
    panel_grid_major_y=element_blank(),
    panel_grid_minor_y=element_blank(),
    panel_border=element_blank(),
    axis_ticks_major=element_blank(),
    axis_ticks_minor=element_blank(),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(size=12, color=INK, weight="bold"),
)

plot = (
    ggplot(df, aes(x=LANGUAGE, y=USERS))
    + geom_bar(
        aes(alpha="highlight"),
        stat="identity",
        fill=IMPRINT_PALETTE[0],
        color=PAGE_BG,
        size=0.3,
        width=0.7,
        show_legend=False,
    )
    + scale_alpha_manual(values={True: 1.0, False: 0.45})
    + geom_text(aes(label="label"), nudge_y=top * 0.02, ha="left", size=4.5, color=INK_SOFT)
    + coord_flip()
    + scale_y_continuous(expand=(0, 0, 0.12, top * 0.046))
    + labs(title="bar-horizontal · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
