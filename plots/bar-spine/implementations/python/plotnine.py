"""anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — position 1 always the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CATEGORY = "Product category"  # role: x_category
OUTCOME = "Outcome"  # role: fill_category
ORDERS = "Orders"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("orders.csv")
# E-commerce order outcomes by product category, worst return rate first, so
# the story "where do returns hurt most" lands on Apparel before Books.
df = pd.DataFrame(
    {
        CATEGORY: ["Apparel"] * 3 + ["Electronics"] * 3 + ["Home & Garden"] * 3 + ["Toys"] * 3 + ["Books"] * 3,
        OUTCOME: ["Kept", "Exchanged", "Refunded"] * 5,
        ORDERS: [780, 120, 300, 650, 70, 180, 410, 20, 70, 320, 5, 25, 240, 2, 8],
    }
)

# Plot: reads only df and the constants above
category_order = df[CATEGORY].unique().tolist()
outcome_order = df[OUTCOME].unique().tolist()

# Derived columns
TOTAL, XMIN, XMAX, XCENTER = "total", "xmin", "xmax", "xcenter"
YMIN, YMAX, YLABEL, LABEL = "ymin", "ymax", "ylabel", "label"

# Marginal totals and bar widths (width ∝ order volume per category)
totals = df.groupby(CATEGORY, sort=False)[ORDERS].sum().reindex(category_order).rename(TOTAL).reset_index()
totals["width"] = totals[TOTAL] / totals[TOTAL].sum()
totals[XMAX] = totals["width"].cumsum()
totals[XMIN] = totals[XMAX] - totals["width"]
totals[XCENTER] = (totals[XMIN] + totals[XMAX]) / 2

# Conditional proportions, stacked in the data's outcome order
df = df.merge(totals[[CATEGORY, TOTAL, XMIN, XMAX, XCENTER]], on=CATEGORY)
df["prop"] = df[ORDERS] / df[TOTAL]
df[CATEGORY] = pd.Categorical(df[CATEGORY], categories=category_order, ordered=True)
df[OUTCOME] = pd.Categorical(df[OUTCOME], categories=outcome_order, ordered=True)
df = df.sort_values([CATEGORY, OUTCOME]).reset_index(drop=True)
df[YMAX] = df.groupby(CATEGORY, observed=True)["prop"].cumsum()
df[YMIN] = df[YMAX] - df["prop"]
df[YLABEL] = (df[YMIN] + df[YMAX]) / 2
df[LABEL] = df["prop"].apply(lambda p: f"{p:.0%}" if p >= 0.06 else "")

# X-axis: one tick per category, centered under each variable-width bar
x_breaks = totals[XCENTER].tolist()
x_labels = [f"{c}\n(n={t:,})" for c, t in zip(totals[CATEGORY], totals[TOTAL], strict=True)]

# Outcome -> Imprint slot: the first outcome keeps the mandatory brand green; a
# "Refunded" outcome is the genuine dollar loss so it borrows the semantic-red
# anchor (slot 5) instead of the next ordinal slot, making the costliest
# segment jump out in every category.
SEMANTIC = {"Refunded": IMPRINT_PALETTE[4]}
fill_values = {o: SEMANTIC.get(o, IMPRINT_PALETTE[i]) for i, o in enumerate(outcome_order)}

# Label ink: white on the dark fills, dark ink on the light lavender fill (contrast)
LIGHT_FILLS = {IMPRINT_PALETTE[1]}
label_colors = {o: "#1A1A17" if fill_values[o] in LIGHT_FILLS else "white" for o in outcome_order}

anyplot_theme = theme(
    figure_size=(8, 4.5),
    text=element_text(size=7),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_ticks=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=10, weight="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=8),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
)

plot = (
    ggplot(df)
    + geom_rect(aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=OUTCOME), color=PAGE_BG, size=0.5)
    + geom_text(aes(x=XCENTER, y=YLABEL, label=LABEL, color=OUTCOME), size=7, fontweight="bold")
    + scale_color_manual(values=label_colors, limits=outcome_order, guide=None)
    + scale_fill_manual(values=fill_values, name=OUTCOME, limits=outcome_order)
    + scale_x_continuous(breaks=x_breaks, labels=x_labels, limits=(0, 1), expand=(0, 0))
    + scale_y_continuous(
        breaks=[0, 0.25, 0.5, 0.75, 1.0], labels=["0%", "25%", "50%", "75%", "100%"], limits=(0, 1), expand=(0, 0)
    )
    + labs(
        x=f"{CATEGORY} (bar width ∝ order volume)",
        y="Share of Orders",
        title="Product Returns by Category · bar-spine · python · plotnine · anyplot.ai",
    )
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
