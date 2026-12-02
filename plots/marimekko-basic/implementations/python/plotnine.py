""" anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_rect,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical categorical order, brand green first
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_MIN_SHARE = 10  # segments taller than this share (%) get a value label

REGION = "Market Segment (width = total market size)"  # role: x_category
PRODUCT = "Product Line"  # role: y_category
VALUE = "Revenue ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
regions = ["North America", "Europe", "Asia Pacific", "Latin America"]
products = ["Electronics", "Software", "Services", "Hardware"]
revenue = [
    [180, 120, 90, 60],  # North America: total 450
    [140, 80, 100, 40],  # Europe: total 360
    [200, 60, 40, 80],  # Asia Pacific: total 380
    [50, 30, 40, 30],  # Latin America: total 150
]
df = pd.DataFrame(
    {
        REGION: [r for r in regions for _ in products],
        PRODUCT: products * len(regions),
        VALUE: [v for row in revenue for v in row],
    }
)

# Plot
# Bar widths: each region's share of the grand total, columns in alphabetical order
region_totals = df.groupby(REGION)[VALUE].sum().rename("total").reset_index()
region_totals["width_pct"] = region_totals["total"] / region_totals["total"].sum() * 100
region_totals["xmax"] = region_totals["width_pct"].cumsum()
region_totals["xmin"] = region_totals["xmax"] - region_totals["width_pct"]
region_totals["xcenter"] = (region_totals["xmin"] + region_totals["xmax"]) / 2

# Segment heights: share within the region, stacked in the data's product order
plot_df = df.merge(region_totals, on=REGION)
plot_df["pct_within"] = plot_df[VALUE] / plot_df["total"] * 100
product_order = df[PRODUCT].unique().tolist()
plot_df["product_rank"] = plot_df[PRODUCT].map({p: i for i, p in enumerate(product_order)})
plot_df = plot_df.sort_values([REGION, "product_rank"]).reset_index(drop=True)
plot_df["ymax"] = plot_df.groupby(REGION)["pct_within"].cumsum()
plot_df["ymin"] = plot_df["ymax"] - plot_df["pct_within"]
plot_df["ycenter"] = (plot_df["ymin"] + plot_df["ymax"]) / 2

# Value labels on the larger segments only
plot_df["label"] = [
    f"${v:g}M" if h > LABEL_MIN_SHARE else "" for v, h in zip(plot_df[VALUE], plot_df["pct_within"], strict=True)
]
label_df = plot_df[plot_df["label"] != ""].reset_index(drop=True)

# Title fontsize scales down from the 12pt default since the descriptive
# prefix pushes the mandated title past the 67-char baseline
title = "Market Share by Region · marimekko-basic · python · plotnine · anyplot.ai"
title_fontsize = round(12 * min(1.0, 67 / len(title)))

plot = (
    ggplot(plot_df)
    + geom_rect(aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=PRODUCT), color=PAGE_BG, size=1.0)
    + geom_label(
        data=label_df,
        mapping=aes(x="xcenter", y="ycenter", label="label"),
        size=7.5,
        color=INK,
        fill=ELEVATED_BG,
        label_size=0.15,
        label_r=0.05,
        label_padding=0.1,
        fontweight="bold",
    )
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=product_order)
    + scale_x_continuous(
        breaks=region_totals["xcenter"].tolist(), labels=region_totals[REGION].tolist(), expand=(0.01, 0.01)
    )
    + scale_y_continuous(breaks=[0, 25, 50, 75, 100], labels=["0%", "25%", "50%", "75%", "100%"], expand=(0.01, 0.01))
    + labs(x=REGION, y="Product Share (%)", title=title, fill=PRODUCT)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_minor_y=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        plot_title=element_text(size=title_fontsize, ha="center", weight="bold", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_position="right",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
