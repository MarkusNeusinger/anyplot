"""anyplot.ai
scatter-text: Scatter Plot with Text Labels Instead of Points
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_continuous,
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

# Columns: set these to your table's column names
X = "Dimension 1"  # role: x
Y = "Dimension 2"  # role: y
LABEL = "Word"  # role: label
CATEGORY = "Topic"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# Simulated 2D projection of word embeddings
np.random.seed(42)
words = [
    # Beach
    ("sandcastle", -1.2, 2.1, "Beach"),
    ("sunscreen", -0.8, 1.5, "Beach"),
    ("parasol", -0.5, 1.3, "Beach"),
    ("seashell", -1.5, 1.8, "Beach"),
    ("lifeguard", -0.3, 1.6, "Beach"),
    # Library
    ("novel", 2.0, -0.5, "Library"),
    ("atlas", 1.8, 0.2, "Library"),
    ("catalog", 1.5, 0.8, "Library"),
    ("librarian", 1.2, 1.0, "Library"),
    ("bookshelf", 2.2, -0.2, "Library"),
    # Castle
    ("drawbridge", -2.0, -1.5, "Castle"),
    ("knight", -1.0, -0.5, "Castle"),
    ("moat", -1.8, -1.0, "Castle"),
    ("dungeon", -0.7, -0.8, "Castle"),
    ("banner", -2.2, -1.2, "Castle"),
    # Camping
    ("tent", 0.5, 2.5, "Camping"),
    ("campfire", 0.3, 2.2, "Camping"),
    ("lantern", 0.8, 1.8, "Camping"),
    ("hammock", 1.0, 1.2, "Camping"),
    ("sleeping bag", 1.5, 1.5, "Camping"),
    # Bakery
    ("flour", -1.8, 0.5, "Bakery"),
    ("dough", -0.2, 0.3, "Bakery"),
    ("croissant", -1.5, 0.2, "Bakery"),
    ("rye loaf", 0.2, 1.1, "Bakery"),
    ("cinnamon", -1.2, -0.3, "Bakery"),
]
df = pd.DataFrame(words, columns=[LABEL, X, Y, CATEGORY])
df[X] = df[X] + np.random.normal(0, 0.1, len(df))
df[Y] = df[Y] + np.random.normal(0, 0.1, len(df))

# Plot: reads only df and the constants above
groups = df[CATEGORY].unique().tolist()
plot = (
    ggplot(df, aes(x=X, y=Y, label=LABEL, color=CATEGORY))
    + geom_text(size=8, alpha=0.9, fontweight="bold")
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_x_continuous(expand=(0.08, 0))
    + guides(color=guide_legend(override_aes={"size": 16, "alpha": 1}))
    + labs(title="scatter-text · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
