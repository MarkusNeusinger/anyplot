""" anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_line,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: names of the helper columns the plot code derives from df
DIMENSION = "dimension"
POSITION = "axis position"
NORMALIZED = "normalized value"
OBSERVATION = "observation"
AXIS_END = "axis end"
LABEL = "label"
LABEL_Y = "label y"
LABEL_X = "label x"
TOOLTIP = "measured value"

# Columns: set these to your table's column names
DIMENSIONS = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: dimension_
SPECIES = "Species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
# 30 iris observations (10 per species), 4 measured dimensions
df = pd.DataFrame(
    {
        DIMENSIONS[0]: [5.1, 4.9, 4.7, 4.6, 5.0, 5.4, 4.6, 5.0, 4.4, 4.9]
        + [7.0, 6.4, 6.9, 5.5, 6.5, 5.7, 6.3, 4.9, 6.6, 5.2]
        + [6.3, 5.8, 7.1, 6.3, 6.5, 7.6, 4.9, 7.3, 6.7, 7.2],
        DIMENSIONS[1]: [3.5, 3.0, 3.2, 3.1, 3.6, 3.9, 3.4, 3.4, 2.9, 3.1]
        + [3.2, 3.2, 3.1, 2.3, 2.8, 2.8, 3.3, 2.4, 2.9, 2.7]
        + [3.3, 2.7, 3.0, 2.9, 3.0, 3.0, 2.5, 2.9, 2.5, 3.6],
        DIMENSIONS[2]: [1.4, 1.4, 1.3, 1.5, 1.4, 1.7, 1.4, 1.5, 1.4, 1.5]
        + [4.7, 4.5, 4.9, 4.0, 4.6, 4.5, 4.7, 3.3, 4.6, 3.9]
        + [6.0, 5.1, 5.9, 5.6, 5.8, 6.6, 4.5, 6.3, 5.8, 6.1],
        DIMENSIONS[3]: [0.2, 0.2, 0.2, 0.2, 0.2, 0.4, 0.3, 0.2, 0.2, 0.1]
        + [1.4, 1.5, 1.5, 1.3, 1.5, 1.3, 1.6, 1.0, 1.3, 1.4]
        + [2.5, 1.9, 2.1, 1.8, 2.2, 2.1, 1.7, 1.8, 1.8, 2.5],
        SPECIES: ["Setosa"] * 10 + ["Versicolor"] * 10 + ["Virginica"] * 10,
    }
)

# Plot: reads only df and the constants above
n_axes = len(DIMENSIONS)
groups = list(dict.fromkeys(df[SPECIES].dropna()))

# Bring every dimension to 0-1 so no variable's units squeeze the others flat
low = df[DIMENSIONS].min()
high = df[DIMENSIONS].max()
scaled = (df[DIMENSIONS] - low) / (high - low)

# One row per observation and axis; the species order fixes the color order
scaled[SPECIES] = df[SPECIES]
scaled[OBSERVATION] = df.index
lines = scaled.melt(id_vars=[SPECIES, OBSERVATION], var_name=DIMENSION, value_name=NORMALIZED)
lines[POSITION] = lines[DIMENSION].map({name: i for i, name in enumerate(DIMENSIONS)})
lines[SPECIES] = pd.Categorical(lines[SPECIES], categories=groups, ordered=True)

# Hover text: measured value in its own unit, e.g. "Sepal length: 7.6 cm"
measured = df[DIMENSIONS].melt(value_name="measured")["measured"].to_numpy()
parts = lines[DIMENSION].str.extract(r"^(?P<name>.*?)\s*(?:\((?P<unit>[^)]*)\))?$")
unit = parts["unit"].fillna("").map(lambda u: f" {u}" if u else "")
lines[TOOLTIP] = parts["name"] + ": " + pd.Series(measured, index=lines.index).round(1).astype(str) + unit

# Vertical axis bars, dimension names below them, min and max values beside them
axes = pd.DataFrame({POSITION: range(n_axes), NORMALIZED: 0.0, AXIS_END: 1.0})
names = pd.DataFrame({LABEL_X: range(n_axes), LABEL_Y: -0.1, LABEL: DIMENSIONS})
extremes = pd.DataFrame(
    {
        LABEL_X: [i - 0.08 for i in range(n_axes) for _ in (0, 1)],
        LABEL_Y: [0.0, 1.0] * n_axes,
        LABEL: [f"{v:.1f}" for i in range(n_axes) for v in (low.iloc[i], high.iloc[i])],
    }
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid=element_blank(),
    axis_title=element_blank(),
    axis_text=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    plot_title=element_text(color=INK, size=16),
    legend_position="bottom",
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=11),
)

plot = (
    ggplot()
    + geom_segment(aes(x=POSITION, y=NORMALIZED, xend=POSITION, yend=AXIS_END), data=axes, color=INK_SOFT, size=1)
    + geom_line(
        aes(x=POSITION, y=NORMALIZED, group=OBSERVATION, color=SPECIES),
        data=lines,
        size=0.9,
        alpha=0.55,
        tooltips=layer_tooltips().title(f"@{{{SPECIES}}}").line(f"@{{{TOOLTIP}}}"),
    )
    + scale_color_manual(values=IMPRINT_PALETTE[: len(groups)])
    + geom_text(aes(x=LABEL_X, y=LABEL_Y, label=LABEL), data=names, size=8, color=INK)
    + geom_text(aes(x=LABEL_X, y=LABEL_Y, label=LABEL), data=extremes, size=7, color=INK_SOFT, hjust=1)
    + scale_x_continuous(limits=(-0.45, n_axes - 0.55))
    + scale_y_continuous(limits=(-0.2, 1.08))
    + labs(title="parallel-basic · python · letsplot · anyplot.ai", color=SPECIES)
    + ggsize(800, 450)
    + anyplot_theme
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
