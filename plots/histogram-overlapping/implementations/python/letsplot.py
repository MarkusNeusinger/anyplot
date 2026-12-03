""" anyplot.ai
histogram-overlapping: Overlapping Histograms
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
"""

import os
import shutil

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_histogram,
    geom_text,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BIN_WIDTH = 20  # shared bin width in the value's unit, so every group covers the same intervals

# Columns: set these to your table's column names
RESPONSE_TIME = "Response Time (ms)"  # role: values
CONDITION = "Condition"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
control = np.random.normal(loc=450, scale=80, size=200)
treatment = np.random.normal(loc=380, scale=70, size=200)
df = pd.DataFrame(
    {RESPONSE_TIME: np.concatenate([control, treatment]), CONDITION: ["Control"] * 200 + ["Treatment"] * 200}
)

# Plot: reads only df and the constants above
groups = list(df[CONDITION].unique())
means = df.groupby(CONDITION, sort=False)[RESPONSE_TIME].mean()

# Explicit bin width + shared boundary so all groups align on identical edges
bin_start = np.floor(df[RESPONSE_TIME].min() / BIN_WIDTH) * BIN_WIDTH
edges = np.arange(bin_start, df[RESPONSE_TIME].max() + BIN_WIDTH, BIN_WIDTH)
peak_count = max(np.histogram(g, bins=edges)[0].max() for _, g in df.groupby(CONDITION, sort=False)[RESPONSE_TIME])

# Mean-line callouts, anchored just above the tallest bar; the lower mean's label sits left of its line
annotations = pd.DataFrame(
    {
        "x": means.to_numpy(),
        "y": peak_count * 1.12,
        "label": [f"{g}  {m:.0f} ms" for g, m in means.items()],
        "color": [IMPRINT_PALETTE[i] for i in range(len(groups))],
    }
)
lowest = means.to_numpy().argmin()

# Distinctive lets-plot touch: custom tooltip content for the interactive HTML export
bar_tooltips = layer_tooltips().line(f"@{{{CONDITION}}}").line("Response time|^x ms").line("Count|^y")

# Theme-adaptive styling
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major_y=element_line(color=RULE, size=0.3),
    panel_grid_minor_y=element_blank(),
    panel_grid_major_x=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.3),
    panel_border=element_blank(),
    plot_title=element_text(size=16, color=INK),
    plot_subtitle=element_text(size=11, color=INK_SOFT),
    legend_background=element_rect(fill=ELEVATED_BG, color=""),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=11, color=INK),
    legend_position="top",
)

# Overlapping histograms with aligned bins, mean reference lines, and mean-value callouts
plot = ggplot(df, aes(x=RESPONSE_TIME, fill=CONDITION)) + geom_histogram(
    alpha=0.55,
    binwidth=BIN_WIDTH,
    boundary=bin_start,
    position="identity",
    color=PAGE_BG,
    size=0.3,
    tooltips=bar_tooltips,
)
for i, row in annotations.iterrows():
    left = i == lowest
    plot = (
        plot
        + geom_vline(xintercept=row["x"], color=row["color"], linetype="dashed", size=1.1, alpha=0.9)
        + geom_text(
            aes(x="x", y="y", label="label"),
            data=annotations.iloc[[i]],
            color=row["color"],
            size=3.2,
            hjust=1 if left else 0,
            nudge_x=-8 if left else 8,
            fontface="bold",
        )
    )
plot = (
    plot
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + labs(
        y="Count",
        title="histogram-overlapping · python · letsplot · anyplot.ai",
        subtitle=f"Intervention shifts the mean left by {means.max() - means.min():.0f} ms",
    )
    + ggsize(800, 450)
    + anyplot_theme
)

# Save as PNG (scale 4x to get 3200 × 1800 px)
ggsave(plot, filename=f"plot-{THEME}.png", scale=4)

# Save as HTML for interactivity
ggsave(plot, filename=f"plot-{THEME}.html")

# Move files from lets-plot-images subdirectory to current directory
if os.path.exists("lets-plot-images"):
    for file in os.listdir("lets-plot-images"):
        src = os.path.join("lets-plot-images", file)
        if os.path.isfile(src):
            shutil.move(src, file)
    shutil.rmtree("lets-plot-images")
