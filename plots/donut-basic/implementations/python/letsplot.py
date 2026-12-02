""" anyplot.ai
donut-basic: Basic Donut Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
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

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BUDGET = "Budget ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame({DEPARTMENT: ["Marketing", "Operations", "R&D", "Sales", "HR"], BUDGET: [28, 22, 25, 18, 7]})

# Plot: reads only df and the constants above
total = df[BUDGET].sum()
df["pct"] = df[BUDGET] / total * 100
df[DEPARTMENT] = pd.Categorical(df[DEPARTMENT], categories=df[DEPARTMENT].unique(), ordered=True)
center_df = pd.DataFrame({"x": [0.0], "y": [0.0], "label": [f"Total\n${total:g}M"]})

TITLE = "donut-basic · python · letsplot · anyplot.ai"

plot = (
    ggplot(df)  # noqa: F405
    + geom_pie(  # noqa: F405
        aes(slice=BUDGET, fill=DEPARTMENT),  # noqa: F405
        stat="identity",
        size=40,
        hole=0.5,
        labels=layer_labels()  # noqa: F405
        .line("@pct")
        .format("pct", "{.0f}%")
        .size(11),
    )
    + geom_label(  # noqa: F405
        aes(x="x", y="y", label="label"),  # noqa: F405
        data=center_df,
        size=10,
        color=INK,
        fill=ELEVATED_BG,
        label_padding=0.6,
        label_r=0.2,
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)  # noqa: F405
    + labs(title=TITLE)  # noqa: F405
    + ggsize(600, 600)  # noqa: F405  → scale=4 → 2400×2400 PNG
    + theme_void()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        plot_title=element_text(size=16, hjust=0.5, color=INK),  # noqa: F405
        legend_title=element_text(size=12, color=INK),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),  # noqa: F405
        legend_position="bottom",
    )
)

export_ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
export_ggsave(plot, filename=f"plot-{THEME}.html", path=".")
