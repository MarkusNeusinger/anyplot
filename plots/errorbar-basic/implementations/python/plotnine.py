"""anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_errorbar,
    geom_point,
    ggplot,
    labs,
    position_dodge,
    scale_color_manual,
    scale_x_discrete,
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SITE = "Sampling Site"  # role: x
METHOD = "Method"  # role: extra
CONCENTRATION = "Nitrate Concentration (mg/L)"  # role: y
ERROR = "Standard error (mg/L)"  # role: error

# Data: replace this block with your own table, for example df = pd.read_csv("nitrate.csv")
df = pd.DataFrame(
    {
        SITE: ["Mill Creek", "Oak Ford", "Heron Bend", "Stone Weir", "Alder Pool", "Reed Lock"] * 3,
        METHOD: ["Standard"] * 6 + ["Enhanced"] * 6 + ["Automated"] * 6,
        CONCENTRATION: [36.2, 39.8, 42.1, 37.5, 43.6, 40.4]
        + [48.5, 52.3, 55.7, 49.2, 56.1, 51.8]
        + [61.4, 65.8, 69.2, 58.6, 67.3, 63.5],
        ERROR: [1.8, 2.1, 1.6, 2.3, 1.9, 2.0] + [3.2, 2.8, 3.5, 3.0, 2.6, 3.4] + [5.1, 6.3, 4.8, 7.2, 5.5, 6.0],
    }
)

# Plot: reads only df and the constants above
df["ymin"] = df[CONCENTRATION] - df[ERROR]
df["ymax"] = df[CONCENTRATION] + df[ERROR]

methods = df[METHOD].unique().tolist()
reference = df[df[METHOD] == methods[0]]
site_order = reference.sort_values(CONCENTRATION)[SITE].tolist()
spread_ratio = df[df[METHOD] == methods[-1]][ERROR].mean() / reference[ERROR].mean()

dodge = position_dodge(width=0.6)

title = "errorbar-basic · python · plotnine · anyplot.ai"
subtitle = (
    f"{methods[-1]} sampling shows about {spread_ratio:.0f}× wider uncertainty than {methods[0]} across all sites"
)

plot = (
    ggplot(df, aes(x=SITE, y=CONCENTRATION, color=METHOD, group=METHOD))
    + geom_errorbar(aes(ymin="ymin", ymax="ymax"), width=0.18, size=1.1, position=dodge)
    + geom_point(size=3, position=dodge)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=methods)
    + scale_x_discrete(limits=site_order)
    + labs(title=title, subtitle=subtitle)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.10),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_line_y=element_blank(),
        axis_ticks=element_blank(),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        plot_subtitle=element_text(size=9, color=INK_MUTED),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
        legend_position="right",
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
