"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Prevent script directory from shadowing the plotnine package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    geom_segment,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Dot width: 46 px at 400 dpi is 8.28 pt
DOT_SIZE = 4.68

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
BOOK = "Book"  # role: category
CRITICS = "Critics"  # role: start_value
READERS = "Readers"  # role: end_value

# Data: mean rating (0 to 10) of ten invented books by critics and by readers; replace with e.g. df = pd.read_csv("ratings.csv")
df = pd.DataFrame(
    {
        BOOK: [
            "Salt Harbor Winter",
            "The Glass Orchard",
            "Midnight Cartographers",
            "A Quiet Lighthouse",
            "Paper Kingdoms",
            "Ember and Ash",
            "The Long Meridian",
            "Hollow Crown Road",
            "Velvet Archipelago",
            "Distant Clockwork Sea",
        ],
        CRITICS: [5.6, 6.1, 4.4, 7.0, 6.5, 5.2, 8.9, 7.8, 8.2, 8.1],
        READERS: [8.5, 8.4, 6.2, 8.4, 7.4, 5.3, 8.4, 6.6, 6.3, 5.4],
    }
)

# Plot: reads only df and the constants above
df_segments = df.assign(diff=(df[READERS] - df[CRITICS]).round(1)).sort_values("diff", kind="stable")
df_segments["label"] = df_segments["diff"].map(lambda d: "0.0" if d == 0 else f"{d:+.1f}".replace("-", "\u2212"))
df_segments["label_x"] = df_segments[READERS] + df_segments["diff"].map(lambda d: -0.15 if d < 0 else 0.15)
df_segments["label_ha"] = df_segments["diff"].map(lambda d: "right" if d < 0 else "left")
order = df_segments[BOOK].tolist()
df_segments[BOOK] = pd.Categorical(df_segments[BOOK], categories=order, ordered=True)

df_points = df_segments.melt(id_vars=BOOK, value_vars=[CRITICS, READERS], var_name="group", value_name="value")
df_points["group"] = pd.Categorical(df_points["group"], categories=[CRITICS, READERS], ordered=True)

axis_lo = int(np.floor(df[[CRITICS, READERS]].min().min() - 0.8))
axis_hi = int(np.ceil(df[[CRITICS, READERS]].max().max() + 0.8))

plot = (
    ggplot()
    + geom_segment(
        aes(x=CRITICS, xend=READERS, y=BOOK, yend=BOOK), data=df_segments, color=INK_SOFT, size=0.8, alpha=0.5
    )
    + geom_point(aes(x="value", y=BOOK, color="group"), data=df_points, size=DOT_SIZE, stroke=0)
    + geom_label(
        aes(x="label_x", y=BOOK, label="label", ha="label_ha"),
        data=df_segments,
        color=INK_SOFT,
        fill=PAGE_BG,
        size=8,
        label_size=0,
        boxstyle="square,pad=0.15",
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=[CRITICS, READERS])
    + scale_x_continuous(limits=(axis_lo, axis_hi), breaks=list(range(axis_lo, axis_hi + 1)))
    + labs(
        x="Mean rating (0 to 10)",
        y="",
        title="Book Ratings · dumbbell-basic · python · plotnine · anyplot.ai",
        color="",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_position="top",
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
