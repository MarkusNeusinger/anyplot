"""anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: plotnine 0.15.8 | Python 3.13.16
Quality: pending | Updated: 2026-10-09
"""

import os

import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_log10,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic order: green normal curve, lavender flat curve, matte red inverted (recession signal) curve
SERIES_COLORS = [IMPRINT_PALETTE[i] for i in (0, 1, 4, 2, 3, 5, 6, 7)]

# Constants
INVERSION_LABEL = "Inversion zone (short-term > long-term)"

# Columns: set these to your table's column names
MATURITY = "Maturity"  # role: maturity
MATURITY_YEARS = "Maturity (years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct
DATE = "Curve date"  # role: date

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
# Approximate U.S. Treasury par yields for three dated curves (normal, flat, inverted)
maturity_labels = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
maturity_years = [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
curves = {
    "2021-06-15 · Normal": [0.05, 0.05, 0.05, 0.07, 0.20, 0.43, 0.80, 1.20, 1.50, 2.08, 2.19],
    "2006-12-29 · Flat": [4.90, 5.02, 5.00, 4.94, 4.82, 4.79, 4.70, 4.68, 4.71, 4.90, 4.81],
    "2024-07-01 · Inverted": [5.49, 5.47, 5.34, 5.07, 4.75, 4.55, 4.38, 4.40, 4.36, 4.62, 4.51],
}
df = pd.concat(
    pd.DataFrame({MATURITY: maturity_labels, MATURITY_YEARS: maturity_years, YIELD: yields, DATE: date})
    for date, yields in curves.items()
)

# Plot: reads only df and the constants above
curve_order = df[DATE].dropna().unique().tolist()
df[DATE] = pd.Categorical(df[DATE], categories=curve_order, ordered=True)
ticks = df.dropna(subset=[MATURITY, MATURITY_YEARS]).drop_duplicates(MATURITY_YEARS)

# Inversion zone: the last curve, from its shortest maturity to where its yield bottoms out
last = df[df[DATE] == curve_order[-1]]
trough = last.loc[last[YIELD].idxmin()]
zone_x0 = df[MATURITY_YEARS].min()
zone_x1 = trough[MATURITY_YEARS]
zone_y0 = trough[YIELD]
zone_y1 = last[YIELD].max()
pad = (df[YIELD].max() - df[YIELD].min()) * 0.015

# Title with length-scaled fontsize (see prompts/plot-generator.md)
title = "U.S. Treasury Yield Curves · line-yield-curve · python · plotnine · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12

plot = (
    ggplot(df, aes(x=MATURITY_YEARS, y=YIELD, color=DATE))
    + annotate(
        "rect",
        xmin=zone_x0 / 1.15,
        xmax=zone_x1 * 1.1,
        ymin=zone_y0 - pad,
        ymax=zone_y1 + pad,
        fill=IMPRINT_PALETTE[4],
        alpha=0.12,
    )
    + annotate(
        "text",
        x=zone_x0 / 1.1,
        y=zone_y1 + pad * 3,
        label=INVERSION_LABEL,
        size=9,
        color=INK_SOFT,
        fontstyle="italic",
        ha="left",
    )
    # geom layers sized for 3200×1800 canvas
    + geom_line(size=2.0, alpha=0.85)
    + geom_point(size=3.5, alpha=0.9)
    + scale_x_log10(breaks=ticks[MATURITY_YEARS].tolist(), labels=ticks[MATURITY].tolist(), expand=(0.04, 0))
    + scale_y_continuous(labels=lambda b: [f"{v:.1f}%" for v in b])
    + scale_color_manual(values=SERIES_COLORS, limits=curve_order)
    # guide_legend for fine-grained legend control
    + guides(color=guide_legend(override_aes={"size": 3, "alpha": 1}))
    + labs(x=MATURITY, y=YIELD, color=DATE, title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(family="sans-serif", color=INK),
        axis_title=element_text(size=10, color=INK, margin={"t": 8, "r": 8}),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=title_fontsize, weight="bold", color=INK, margin={"b": 10}),
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position=(0.25, 0.4),
        legend_background=element_rect(fill=ELEVATED_BG, alpha=0.9, color=INK_SOFT),
        legend_key=element_rect(fill="none", color="none"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
