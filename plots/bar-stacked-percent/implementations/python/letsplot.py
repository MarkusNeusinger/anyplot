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

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic Imprint colors (green = renewable, ochre = fossil coal); other sources fall back to the palette
SEMANTIC = {"Renewables": "#009E73", "Coal": "#BD8233", "Natural Gas": "#4467A3", "Nuclear": "#C475FD"}
# Label ink per fill, chosen for WCAG AA contrast against each Imprint color
WHITE_INK_FILLS = {"#4467A3", "#AE3030", "#954477"}

COUNTRY = "Country"  # role: category
SOURCE = "Energy Source"  # role: component
SHARE = "Share (%)"  # role: value

# Data: Energy source mix by country, ranked by renewable share (descending)
df = pd.DataFrame(
    {
        COUNTRY: ["Spain"] * 5 + ["Germany"] * 5 + ["Italy"] * 5 + ["UK"] * 5 + ["France"] * 5 + ["Poland"] * 5,
        SOURCE: ["Coal", "Natural Gas", "Nuclear", "Renewables", "Other"] * 6,
        SHARE: [
            3,
            22,
            21,
            50,
            4,
            26,
            15,
            6,
            46,
            7,
            6,
            42,
            0,
            45,
            7,
            5,
            38,
            15,
            39,
            3,
            2,
            7,
            68,
            21,
            2,
            68,
            10,
            0,
            17,
            5,
        ],
    }
)

# Plot
# Keep the data's order for bars and for the stacking of the segments
countries = list(df[COUNTRY].dropna().unique())
sources = list(df[SOURCE].dropna().unique())
df[COUNTRY] = pd.Categorical(df[COUNTRY], categories=countries, ordered=True)
df[SOURCE] = pd.Categorical(df[SOURCE], categories=sources, ordered=True)

fills = {s: SEMANTIC.get(s, IMPRINT_PALETTE[i]) for i, s in enumerate(sources)}

# Percentage labels inside segments, with the share normalised per country;
# slivers under 5% are left unlabeled
share_of_total = df[SHARE] / df.groupby(COUNTRY, observed=True)[SHARE].transform("sum") * 100
df["label"] = share_of_total.round().astype(int).astype(str).add("%").where(share_of_total >= 5, "")
df["label_color"] = df[SOURCE].astype(str).map(lambda s: "#FFFFFF" if fills[s] in WHITE_INK_FILLS else "#1A1A17")

plot = (
    ggplot(df, aes(x=COUNTRY, y=SHARE, fill=SOURCE))
    + geom_bar(stat="identity", position="fill", width=0.75, alpha=0.9)
    + geom_text(aes(label="label", color="label_color"), position=position_fill(vjust=0.5), size=3.5, fontface="bold")
    + scale_color_identity()
    + scale_fill_manual(values=[fills[s] for s in sources])
    + scale_y_continuous(format=".0%")
    + labs(title="bar-stacked-percent · python · letsplot · anyplot.ai", x=COUNTRY, y="Share of Energy Mix")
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
