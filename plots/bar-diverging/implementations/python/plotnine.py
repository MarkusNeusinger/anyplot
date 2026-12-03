""" anyplot.ai
bar-diverging: Diverging Bar Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
"""

import os

import pandas as pd
from plotnine import (
    aes,
    coord_flip,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_hline,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
POSITIVE_COLOR = IMPRINT_PALETTE[0]  # semantic exception: green for above zero
NEGATIVE_COLOR = IMPRINT_PALETTE[4]  # semantic exception: red for below zero
LABEL_GAP = 0.04  # value label distance from the bar end, as a share of the value range

# Columns: set these to your table's column names
CATEGORY = "Product Category"  # role: category
VALUE = "Net Satisfaction Score (%)"  # role: value
SENTIMENT = "Sentiment"  # role: extra
LABEL = "Label"  # role: extra
LABEL_POS = "Label position"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Mobile App",
            "Customer Service",
            "Website",
            "Delivery Speed",
            "Product Quality",
            "Pricing",
            "Return Policy",
            "Packaging",
            "Email Support",
            "Chat Support",
            "Documentation",
            "Warranty",
        ],
        VALUE: [72, 45, 38, 25, 18, 8, -5, -12, -22, -35, -48, -62],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(VALUE, ascending=True).reset_index(drop=True)
df[CATEGORY] = pd.Categorical(df[CATEGORY], categories=df[CATEGORY], ordered=True)
df[SENTIMENT] = ["Positive" if v >= 0 else "Negative" for v in df[VALUE]]

# Signed value labels: a color-independent cue for direction and magnitude
gap = (df[VALUE].max() - df[VALUE].min()) * LABEL_GAP
df[LABEL] = [f"{v:+.0f}" for v in df[VALUE]]
df[LABEL_POS] = [v + gap if v >= 0 else v - gap for v in df[VALUE]]
is_positive = df[VALUE] >= 0

plot = (
    ggplot(df, aes(x=CATEGORY, y=VALUE, fill=SENTIMENT))
    + geom_bar(stat="identity", width=0.7)
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.8)
    + geom_text(df[is_positive], aes(y=LABEL_POS, label=LABEL), color=INK_SOFT, size=7, ha="left")
    + geom_text(df[~is_positive], aes(y=LABEL_POS, label=LABEL), color=INK_SOFT, size=7, ha="right")
    + coord_flip()
    + scale_fill_manual(
        values={"Positive": POSITIVE_COLOR, "Negative": NEGATIVE_COLOR}, limits=["Positive", "Negative"]
    )
    + labs(title="bar-diverging · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=12),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=9),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
