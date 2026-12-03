""" anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os

import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()  # noqa: F405

THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette: all eight positions, one per curve in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BENCHMARK_YEARS = 10  # the 10-year yield is the long-end reference for an inversion

# Columns: set these to your table's column names
MATURITY = "Maturity"  # role: maturity
MATURITY_YEARS = "Maturity (years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct
DATE = "Date"  # role: date

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
df = pd.DataFrame(
    {
        MATURITY: ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"] * 3,
        MATURITY_YEARS: [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30] * 3,
        YIELD: [1.28, 1.53, 1.72, 1.89, 2.05, 2.19, 2.41, 2.55, 2.66, 2.83, 2.96]
        + [2.09, 2.00, 1.92, 1.75, 1.52, 1.46, 1.44, 1.48, 1.52, 1.77, 1.97]
        + [0.03, 0.03, 0.04, 0.07, 0.14, 0.32, 0.83, 1.18, 1.62, 2.19, 2.35],
        DATE: ["Jan 2018 (Normal)"] * 11 + ["Aug 2019 (Inverted)"] * 11 + ["Mar 2021 (Steep)"] * 11,
    }
)

# Plot: reads only df and the constants above
ticks = df.drop_duplicates(MATURITY).sort_values(MATURITY_YEARS)

# Inversion: the curve whose shortest maturity sits furthest above its benchmark yield
shaded = pd.DataFrame(columns=["x", "lower", "upper"])
label_data = pd.DataFrame(columns=["x", "y", "label"])
best_gap = 0.0
for _, curve in df.groupby(DATE, sort=False):
    curve = curve.sort_values(MATURITY_YEARS)
    benchmark = curve.loc[(curve[MATURITY_YEARS] - BENCHMARK_YEARS).abs().idxmin(), YIELD]
    short_end = curve[(curve[MATURITY_YEARS] < BENCHMARK_YEARS) & (curve[YIELD] >= benchmark)]
    gap = short_end[YIELD].max() - benchmark if len(short_end) else 0.0
    if gap > best_gap:
        best_gap = gap
        shaded = pd.DataFrame({"x": short_end[MATURITY_YEARS], "lower": benchmark, "upper": short_end[YIELD]})
        label_x = (short_end[MATURITY_YEARS].min() * short_end[MATURITY_YEARS].max()) ** 0.5
        label_data = pd.DataFrame(
            {
                "x": [label_x],
                "y": [short_end[YIELD].max() + 0.05 * (df[YIELD].max() - df[YIELD].min())],
                "label": ["Inversion: short yields above the 10Y yield"],
            }
        )

plot = (
    ggplot()  # noqa: F405
    + geom_ribbon(  # noqa: F405
        data=shaded,
        mapping=aes(x="x", ymin="lower", ymax="upper"),  # noqa: F405
        fill="#AE3030",
        color="rgba(0,0,0,0)",
        alpha=0.25,
    )
    + geom_line(  # noqa: F405
        data=df,
        mapping=aes(x=MATURITY_YEARS, y=YIELD, color=DATE),  # noqa: F405
        size=1.0,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"@{{{DATE}}}")
        .line(f"{MATURITY}: @{{{MATURITY}}}")
        .line(f"{YIELD}: @{{{YIELD}}}"),
    )
    + geom_point(  # noqa: F405
        data=df,
        mapping=aes(x=MATURITY_YEARS, y=YIELD, color=DATE),  # noqa: F405
        size=3.5,
        alpha=0.85,
    )
    # geom_text size is in mm, not pt
    + geom_text(  # noqa: F405
        data=label_data,
        mapping=aes(x="x", y="y", label="label"),  # noqa: F405
        color=INK_SOFT,
        size=4,
        fontface="italic",
        hjust=0.2,
    )
    + scale_color_manual(values=IMPRINT_PALETTE)  # noqa: F405
    + scale_x_log10(breaks=ticks[MATURITY_YEARS].tolist(), labels=ticks[MATURITY].tolist())  # noqa: F405
    + labs(x=MATURITY, y=YIELD, title="line-yield-curve · python · letsplot · anyplot.ai", color="")  # noqa: F405
    + ggsize(800, 450)  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        panel_grid_major_y=element_line(color=GRID, size=0.3),  # noqa: F405
        panel_grid_major_x=element_blank(),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        axis_title=element_text(color=INK, size=12),  # noqa: F405
        axis_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
        axis_text_x=element_text(color=INK_SOFT, size=10, angle=0),  # noqa: F405
        axis_line_x=element_line(color=INK_SOFT),  # noqa: F405
        axis_line_y=element_line(color=INK_SOFT),  # noqa: F405
        plot_title=element_text(color=INK, size=16, face="bold"),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        legend_key=element_rect(fill=ELEVATED_BG),  # noqa: F405
        legend_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
        legend_title=element_blank(),  # noqa: F405
        panel_border=element_blank(),  # noqa: F405
        legend_position="top",
    )
)

# Save PNG (scale=4 → 800×450 × 4 = 3200×1800 px) and HTML for the current theme
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)  # noqa: F405
ggsave(plot, f"plot-{THEME}.html", path=".")  # noqa: F405
