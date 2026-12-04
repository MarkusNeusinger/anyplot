"""anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: letsplot 4.11.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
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
    geom_bar,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    position_fill,
    scale_color_identity,
    scale_fill_manual,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, canonical order (first series always #009E73)
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


def label_ink(hex_color):
    """Dark ink on light fills, white on dark fills (relative luminance)."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return "#1A1A17" if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.18 else "#FFFFFF"


# Columns
COUNTRY = "country"  # role: category
SOURCE = "source"  # role: component
SHARE = "share"  # role: value
LABEL = "label"
LABEL_INK = "label_ink"

# Data: energy source mix by country, ranked by renewable share (descending)
shares = {
    "Spain": [3, 22, 21, 50, 4],
    "Germany": [26, 15, 6, 46, 7],
    "Italy": [6, 42, 0, 45, 7],
    "UK": [5, 38, 15, 39, 3],
    "France": [2, 7, 68, 21, 2],
    "Poland": [68, 10, 0, 17, 5],
}
sources = ["Coal", "Natural Gas", "Nuclear", "Renewables", "Other"]

df = pd.DataFrame(
    [
        (country, source, share)
        for country, values in shares.items()
        for source, share in zip(sources, values, strict=True)
    ],
    columns=[COUNTRY, SOURCE, SHARE],
)

# Plot: 100% stacked bar via position="fill"; the text layer groups by source so each
# label is stacked at the centre of its own segment
# The largest source overall (Renewables) takes the green; the others follow the Imprint order
groups = list(df[SOURCE].unique())
largest = df.groupby(SOURCE)[SHARE].sum().idxmax()
green_first = sorted(groups, key=lambda g: g != largest)
fill_of = dict(zip(green_first, IMPRINT, strict=False))
fills = [fill_of[g] for g in groups]

# Text layer data: percent labels, blank on slivers under 5% (too narrow to hold text)
labels = df.copy()
labels[LABEL] = df[SHARE].map(lambda v: f"{v}%" if v >= 5 else "")
labels[LABEL_INK] = df[SOURCE].map(lambda g: label_ink(fill_of[g]))

plot = (
    ggplot(df, aes(x=COUNTRY, y=SHARE, fill=SOURCE))
    + geom_bar(stat="identity", position="fill", width=0.75, alpha=0.9)
    + geom_text(
        aes(label=LABEL, color=LABEL_INK, group=SOURCE),
        data=labels,
        position=position_fill(vjust=0.5),
        size=3.5,
        fontface="bold",
    )
    + scale_color_identity()
    + scale_fill_manual(values=fills)
    + scale_y_continuous(format=".0%")
    + labs(
        title="bar-stacked-percent · python · letsplot · anyplot.ai",
        x="Country",
        y="Share of Energy Mix",
        fill="Energy Source",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=GRID_COLOR, size=0.2),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, face="bold", color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
        panel_grid_major_x=element_blank(),
    )
    + ggsize(800, 450)
)

# Save as PNG (scale 4x for 3200 x 1800 px) and HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
