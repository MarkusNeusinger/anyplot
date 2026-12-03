"""anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: plotnine 0.15.8 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os
import sys


sys.path = [p for p in sys.path if os.path.abspath(p) != os.getcwd()]

import pandas as pd  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from mizani.formatters import percent_format  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_text,
    ggplot,
    labs,
    position_fill,
    scale_color_identity,
    scale_fill_manual,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # Imprint semantic anchor: other/rest

# Imprint palette: all eight positions, one per component in the data's order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SEMANTIC = {"Others": MUTED}  # the aggregate rest-of-market bucket is not a distinct company
LIGHT_INK = "#F0EFE8"  # in-segment label ink on dark fills
DARK_INK = "#1A1A17"  # in-segment label ink on light fills

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
COMPANY = "Company"  # role: component
SHARE = "Market Share"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("market_share.csv")
quarters = ["Q1 2023", "Q2 2023", "Q3 2023", "Q4 2023", "Q1 2024", "Q2 2024"]
df = pd.DataFrame(
    {
        QUARTER: quarters * 4,
        COMPANY: ["Apple"] * 6 + ["Samsung"] * 6 + ["Xiaomi"] * 6 + ["Others"] * 6,
        SHARE: [23, 21, 20, 22, 21, 20]
        + [22, 21, 20, 19, 20, 19]
        + [12, 13, 14, 14, 15, 16]
        + [43, 45, 46, 45, 44, 45],
    }
)


# Plot: reads only df and the constants above
def label_ink(fill):
    """Whichever ink extreme has the higher WCAG contrast against the segment's fill."""
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(fill)]
    return DARK_INK if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.18 else LIGHT_INK


quarters = df[QUARTER].unique().tolist()
companies = df[COMPANY].unique().tolist()
colors = {c: SEMANTIC.get(c, IMPRINT_PALETTE[i]) for i, c in enumerate(companies)}

# Fill-stack midpoint per segment, computed once and shared by bars and labels so both layers agree.
# The first company in the data sits at the bottom of every bar.
stack = df.copy()
stack["rank"] = stack[COMPANY].map({c: i for i, c in enumerate(companies)})
stack[QUARTER] = pd.Categorical(stack[QUARTER], categories=quarters, ordered=True)
stack = stack.sort_values([QUARTER, "rank"])
stack["fraction"] = stack[SHARE] / stack.groupby(QUARTER)[SHARE].transform("sum")
top = stack.groupby(QUARTER, sort=False)["fraction"].cumsum()
stack["label_y"] = top - stack["fraction"] / 2
stack["label"] = stack[SHARE].astype(str) + "%"
stack["label_color"] = stack[COMPANY].map(colors).map(label_ink)
stack[COMPANY] = pd.Categorical(stack[COMPANY], categories=companies[::-1], ordered=True)

# Theme-adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_border=element_blank(),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(color=INK, size=12),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_title=element_text(color=INK, size=8),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_position="right",
    figure_size=(8, 4.5),
)

# 100% stacked bar chart with in-segment percentage labels
plot = (
    ggplot(stack, aes(x=QUARTER, y=SHARE, fill=COMPANY))
    + geom_bar(stat="identity", position=position_fill(), width=0.7)
    + geom_text(aes(y="label_y", label="label", color="label_color"), position="identity", size=4.5, show_legend=False)
    + scale_fill_manual(values=colors)
    + scale_color_identity()
    + scale_y_continuous(labels=percent_format())
    + labs(title="bar-stacked-percent · python · plotnine · anyplot.ai", x=QUARTER, y=SHARE, fill=COMPANY)
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
