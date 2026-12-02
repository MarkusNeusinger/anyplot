""" anyplot.ai
bar-grouped: Grouped Bar Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_col,
    geom_text,
    ggplot,
    ggsave,
    labs,
    position_dodge,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
REGION = "Region"  # role: category
PRODUCT = "Product Category"  # role: group
REVENUE = "Revenue ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
# Regional sales across product categories, ordered by total revenue (descending)
regions = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East"]
df = pd.DataFrame(
    {
        REGION: regions * 3,
        PRODUCT: ["Electronics"] * 5 + ["Apparel"] * 5 + ["Home Goods"] * 5,
        REVENUE: [145, 118, 162, 68, 52, 78, 95, 54, 42, 31, 62, 71, 48, 35, 28],
    }
)

# Plot: reads only df and the constants above
# Keep the data's group order for the dodge (plotnine sorts strings alphabetically)
df[PRODUCT] = pd.Categorical(df[PRODUCT], categories=df[PRODUCT].unique(), ordered=True)
# Highlight the single top-performing region/category pairing as the chart's focal point
top = df.loc[df[REVENUE].idxmax()]
subtitle = f"{top[REGION]} leads all groups at ${top[REVENUE]:.0f}M in {top[PRODUCT]}"

# Theme-adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_border=element_blank(),
    axis_line_x=element_line(color=INK_SOFT, size=0.8),
    axis_line_y=element_line(color=INK_SOFT, size=0.8),
    axis_ticks_major=element_blank(),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    plot_title=element_text(size=12, color=INK),
    plot_subtitle=element_text(size=9, color=INK_SOFT),
    legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
    legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
    figure_size=(8, 4.5),
)

# Plot
plot = (
    ggplot(df, aes(x=REGION, y=REVENUE, fill=PRODUCT))
    + geom_col(position=position_dodge(width=0.75), width=0.65)
    + geom_text(
        aes(label=REVENUE),
        position=position_dodge(width=0.75),
        format_string="${:.0f}",
        va="bottom",
        size=7.5,
        color=INK_SOFT,
    )
    + scale_x_discrete(limits=df[REGION].unique().tolist())
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=df[PRODUCT].unique().tolist())
    + scale_y_continuous(labels=lambda ticks: [f"${v:.0f}M" for v in ticks], expand=(0, 0, 0.12, 0))
    + labs(x=REGION, y=REVENUE, title="bar-grouped · python · plotnine · anyplot.ai", subtitle=subtitle, fill=PRODUCT)
    + anyplot_theme
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5)
