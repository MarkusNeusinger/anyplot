"""anyplot.ai
bar-diverging: Diverging Bar Chart
Library: letsplot 4.11.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave as export_ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette anchors for diverging sentiment bars
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
POSITIVE_COLOR = IMPRINT_PALETTE[0]  # Brand green — positive sentiment
NEGATIVE_COLOR = IMPRINT_PALETTE[4]  # Imprint matte red — semantic anchor for negative sentiment

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
SCORE = "Net Promoter Score (-100 to +100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Product Quality",
            "Customer Service",
            "Pricing",
            "Delivery Speed",
            "Website Usability",
            "Return Policy",
            "Product Selection",
            "Payment Options",
            "Mobile App",
            "Packaging",
            "Technical Support",
            "Loyalty Program",
        ],
        SCORE: [62, 48, -22, 35, -15, 52, 28, 68, -38, 42, -8, 38],
    }
)

# Plot: reads only df and the constants above
SENTIMENT = "Sentiment"
STRENGTH = "Strength"
LABEL_X = "label_x"

# Sort by score so the chart runs from the best to the worst category
df = df.sort_values(SCORE, ascending=True).reset_index(drop=True)
df[CATEGORY] = pd.Categorical(df[CATEGORY], categories=df[CATEGORY].dropna().tolist(), ordered=True)
df[SENTIMENT] = ["Positive" if s >= 0 else "Negative" for s in df[SCORE]]
df[STRENGTH] = df[SCORE].abs()

# Direct value labels beyond each bar end: positive labels sit left-aligned past
# the bar tip, negative labels right-aligned, in two layers.
label_pad = df[STRENGTH].max() * 0.045
df[LABEL_X] = df[SCORE] + label_pad * df[SCORE].apply(lambda v: 1 if v >= 0 else -1)
positives = df[df[SCORE] >= 0]
negatives = df[df[SCORE] < 0]

# Create horizontal diverging bar chart with theme-adaptive styling.
# Fill opacity scales with |score| so the strongest sentiment (the most
# actionable signal) visually dominates the mild responses, adding a second
# encoding dimension on top of the positive/negative hue split.
plot = (
    ggplot(df, aes(x=SCORE, y=CATEGORY, fill=SENTIMENT, alpha=STRENGTH))  # noqa: F405
    + geom_bar(  # noqa: F405
        stat="identity",
        width=0.75,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"@{{{CATEGORY}}}")
        .line(f"Score|@{{{SCORE}}}")
        .line(f"{SENTIMENT}|@{{{SENTIMENT}}}"),
    )
    + geom_vline(xintercept=0, color=INK_SOFT, size=1.0)  # noqa: F405
    + scale_fill_manual(  # noqa: F405
        values={"Positive": POSITIVE_COLOR, "Negative": NEGATIVE_COLOR}
    )
    + scale_alpha(range=[0.55, 1.0], guide="none")  # noqa: F405
    + scale_x_continuous(expand=[0.12, 0])  # noqa: F405
    + labs(x=SCORE, y=CATEGORY, title="bar-diverging · python · letsplot · anyplot.ai")  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        panel_grid_major_x=element_line(color=INK, size=0.3),  # noqa: F405
        panel_grid_major_y=element_blank(),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        plot_title=element_text(size=16, face="bold", color=INK, hjust=0.5),  # noqa: F405
        axis_title_x=element_text(size=12, color=INK),  # noqa: F405
        axis_title_y=element_text(size=12, color=INK),  # noqa: F405
        axis_text_x=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_text_y=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_line_x=element_line(color=INK_SOFT),  # noqa: F405
        axis_line_y=element_line(color=INK_SOFT),  # noqa: F405
        legend_title=element_text(size=10, color=INK),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG),  # noqa: F405
        legend_position="right",
    )
    + ggsize(800, 450)  # noqa: F405
)

# Value labels: one layer per side of zero, skipped when a side has no bars
for side, anchor in ((positives, 0), (negatives, 1)):
    if len(side):
        plot = plot + geom_text(  # noqa: F405
            aes(x=LABEL_X, y=CATEGORY, label=SCORE),  # noqa: F405
            data=side,
            hjust=anchor,
            size=3.6,
            fontface="bold",
            color=INK,
        )

# Save PNG with scale 4x to get 3200 × 1800 px
export_ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)

# Save HTML for interactive version
export_ggsave(plot, filename=f"plot-{THEME}.html", path=".")
