""" anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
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
    geom_hline,
    geom_rect,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme-adaptive chrome tokens (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_LABEL_AREA = 200  # a segment gets a value label from this area (share of width x share of height)

# Columns: set these to your table's column names
REGION = "Region"  # role: x_category
PRODUCT = "Product Line"  # role: y_category
SALES = "Sales (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        REGION: ["North America"] * 4 + ["Europe"] * 4 + ["Asia Pacific"] * 4 + ["Latin America"] * 4,
        PRODUCT: ["Electronics", "Apparel", "Home Goods", "Food & Beverage"] * 4,
        SALES: [120, 85, 65, 45, 95, 110, 55, 60, 180, 70, 90, 85, 40, 35, 25, 30],
    }
)

# Plot: reads only df and the constants above
# Bar width = region's share of the grand total (0-100); segment height = share within the region (0-100)
region_totals = df.groupby(REGION, sort=False)[SALES].sum()
widths = region_totals / region_totals.sum() * 100
x_start = widths.cumsum() - widths

fill_of = dict(zip(df[PRODUCT].unique(), IMPRINT_PALETTE, strict=False))  # scale_fill_manual assigns in this order
rects = df.copy()
rects["total"] = rects[REGION].map(region_totals)
rects["share"] = rects[SALES] / rects["total"] * 100
rects["ymax"] = rects.groupby(REGION, sort=False)["share"].cumsum()
rects["ymin"] = rects["ymax"] - rects["share"]
rects["xmin"] = rects[REGION].map(x_start)
rects["xmax"] = rects["xmin"] + rects[REGION].map(widths)
rects["x_center"] = (rects["xmin"] + rects["xmax"]) / 2
rects["y_center"] = (rects["ymin"] + rects["ymax"]) / 2
area = (rects["xmax"] - rects["xmin"]) * rects["share"]
rects["label"] = [
    f"${v:g}M" if a >= MIN_LABEL_AREA else ""
    for v, a in zip(rects[SALES].astype(float), area.astype(float), strict=True)
]
# Dark value labels on the light fills (green, lavender, ochre), white on the blue one
rects["label_color"] = ["#FFFFFF" if c == IMPRINT_PALETTE[2] else "#1A1A17" for c in rects[PRODUCT].map(fill_of)]

# One row per region: the centered tick position of each bar
centers = rects.drop_duplicates(subset=REGION)

plot = (
    ggplot(rects)
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=PRODUCT),
        color=PAGE_BG,
        size=0.6,
        tooltips=layer_tooltips()
        .line(f"@{{{REGION}}}")
        .line(f"@{{{PRODUCT}}}: $@{{{SALES}}} M")
        .format("@share", ".1f")
        .line("Share of region: @share%"),
    )
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
    + geom_text(aes(x="x_center", y="y_center", label="label", color="label_color"), size=5.5, fontface="bold")
    + scale_color_identity()
    + scale_fill_manual(values=IMPRINT_PALETTE, name=PRODUCT)
    + scale_x_continuous(
        name=f"{REGION} (bar width = share of total sales)",
        breaks=centers["x_center"].tolist(),
        labels=centers[REGION].tolist(),
        limits=[rects["xmin"].min(), rects["xmax"].max()],
        expand=[0, 0],
    )
    + scale_y_continuous(
        name="Share within Region (%)",
        breaks=[0, 25, 50, 75, 100],
        labels=["0%", "25%", "50%", "75%", "100%"],
        limits=[0, rects["ymax"].max()],
    )
    + labs(title="marimekko-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        axis_title=element_text(size=12, color=INK),
        axis_title_x=element_text(size=12, color=INK, margin=[8, 0, 0, 0]),
        axis_text_x=element_text(size=10, color=INK_SOFT, angle=0, hjust=0.5),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
