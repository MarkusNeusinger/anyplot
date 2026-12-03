"""anyplot.ai
scatter-text: Scatter Plot with Text Labels Instead of Points
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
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
X = "Dimension 1 (Paradigm Similarity)"  # role: x
Y = "Dimension 2 (Abstraction Level)"  # role: y
LABEL = "Language"  # role: label
CATEGORY = "Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("embedding.csv")
# Simulated 2D projection of programming language embeddings
np.random.seed(42)
languages = [
    # Object-oriented / General purpose
    ("Python", -1.2, 2.1, "General"),
    ("Java", -0.8, 1.5, "General"),
    ("C#", -0.5, 1.3, "General"),
    ("Ruby", -1.5, 1.8, "General"),
    ("Kotlin", -0.3, 1.6, "General"),
    # Systems / Low-level
    ("C", 2.0, -0.5, "Systems"),
    ("C++", 1.8, 0.2, "Systems"),
    ("Rust", 1.5, 0.8, "Systems"),
    ("Go", 1.2, 1.0, "Systems"),
    ("Zig", 2.2, -0.2, "Systems"),
    # Functional
    ("Haskell", -2.0, -1.5, "Functional"),
    ("Scala", -1.0, -0.5, "Functional"),
    ("Clojure", -1.8, -1.0, "Functional"),
    ("F#", -0.7, -0.8, "Functional"),
    ("Erlang", -2.2, -1.2, "Functional"),
    # Web / Scripting
    ("JavaScript", 0.5, 2.5, "Web"),
    ("TypeScript", 0.3, 2.2, "Web"),
    ("PHP", 0.8, 1.8, "Web"),
    ("Perl", 1.0, 1.2, "Web"),
    ("Lua", 1.5, 1.5, "Web"),
    # Data / Scientific (SQL is declarative, so it sits high on abstraction)
    ("R", -1.8, 0.5, "Data"),
    ("Julia", -0.2, 0.3, "Data"),
    ("MATLAB", -1.5, 0.2, "Data"),
    ("SQL", 0.2, 1.1, "Data"),
    ("SAS", -1.2, -0.3, "Data"),
]
df = pd.DataFrame(languages, columns=[LABEL, X, Y, CATEGORY])
df[X] = df[X] + np.random.normal(0, 0.1, len(df))
df[Y] = df[Y] + np.random.normal(0, 0.1, len(df))

# Plot: reads only df and the constants above
groups = df[CATEGORY].unique().tolist()
plot = (
    ggplot(df, aes(x=X, y=Y, label=LABEL, color=CATEGORY))
    + geom_text(size=8, alpha=0.9, fontweight="bold")
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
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
