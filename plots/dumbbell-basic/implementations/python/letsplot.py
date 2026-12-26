""" anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_discrete,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
NAME = "Person"  # role: category
REST = "At rest"  # role: start_value
STAIRS = "After the stairs"  # role: end_value

# Data: replace this block with your own table, for example df = pd.read_csv("pulse.csv")
df = pd.DataFrame(
    {
        NAME: ["Finn", "Ada", "Ida", "Leo", "Mia", "Noor", "Omar", "Tara", "Zoe", "Jonas"],
        REST: [70, 54, 85, 63, 76, 58, 67, 80, 72, 61],
        STAIRS: [132, 136, 163, 118, 141, 97, 109, 150, 128, 122],
    }
)

# Plot
PULSE = "Pulse (beats per minute)"
PERIOD = "Period"
CHANGE = "Change"
LABEL = "Label"
LABEL_X = "Label x"

# Highest pulse after the stairs on top: a discrete y axis draws its first category at the bottom
df = df.sort_values(STAIRS, kind="stable").reset_index(drop=True)
df[CHANGE] = df[STAIRS] - df[REST]
points = df.melt(id_vars=[NAME], value_vars=[REST, STAIRS], var_name=PERIOD, value_name=PULSE)
# Both values per person ride along for the hover read-out
points[REST] = points[NAME].map(df.set_index(NAME)[REST])
points[STAIRS] = points[NAME].map(df.set_index(NAME)[STAIRS])
points[PERIOD] = pd.Categorical(points[PERIOD], categories=[REST, STAIRS])

low, high = points[PULSE].min(), points[PULSE].max()
span = (high - low) or 1
margin = span * 0.04
label_gap = span * 0.045

# Change label beside the second dot, on the side away from the connector
direction = np.where(df[CHANGE].fillna(0) >= 0, 1, -1)
df[LABEL_X] = df[STAIRS] + direction * label_gap
df[LABEL] = df[CHANGE].map(lambda d: "" if pd.isna(d) else f"{d:+.0f}".replace("-", "\u2212"))

# Scale title fontsize for longer-than-baseline title (floor: 11px)
title = "Pulse Before and After Climbing Stairs · dumbbell-basic · python · letsplot · anyplot.ai"
n = len(title)
title_size = max(11, round(16 * 67 / n)) if n > 67 else 16

plot = (
    ggplot()
    + geom_segment(
        data=df,
        mapping=aes(x=REST, xend=STAIRS, y=NAME, yend=NAME),
        color=INK_SOFT,
        size=1.0,
        alpha=0.55,
        tooltips="none",
    )
    + geom_point(
        data=points,
        mapping=aes(x=PULSE, y=NAME, color=PERIOD),
        size=5,
        tooltips=layer_tooltips()
        .title(f"@{NAME}")
        .line(f"{REST}: @{{{REST}}} bpm")
        .line(f"{STAIRS}: @{{{STAIRS}}} bpm"),
    )
    + geom_text(data=df, mapping=aes(x=LABEL_X, y=NAME, label=LABEL), color=INK, size=5.5, tooltips="none")
    + scale_color_manual(values=IMPRINT_PALETTE[:2], name="")
    + scale_x_continuous(limits=[low - margin, high + margin + label_gap * 1.5], name=PULSE)
    + scale_y_discrete(expand=[0, 0.6])
    + labs(y=NAME, title=title)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_margin=[10, 20, 15, 15],
        legend_background=element_blank(),
        legend_key=element_blank(),
        panel_grid_major_x=element_line(color=RULE, size=0.3),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_blank(),
        panel_grid_minor_y=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        axis_tooltip=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK, hjust=0.5),
        legend_title=element_blank(),
        legend_text=element_text(size=11, color=INK),
        legend_position="top",
    )
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
