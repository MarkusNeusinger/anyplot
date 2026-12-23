""" anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

LetsPlot.setup_html()

# Constants
EQUALITY_LABEL_AT = 0.42  # position of the diagonal's name along the 0-1 share axes
EQUALITY_LABEL_LIFT = 0.05  # how far above the diagonal its name sits

# Columns: set these to your table's column names
PLANT = "Plant"  # role: group
MACHINE_SHARE = "Cumulative share of machines, lowest consumers first"  # role: population_share
ENERGY_SHARE = "Cumulative share of electricity use"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("lorenz.csv")
np.random.seed(42)
plants = {"Stamping presses": (60, 1.10), "CNC machining hall": (80, 0.70), "Final assembly": (45, 0.40)}
frames = []
for plant, (machines, spread) in plants.items():
    annual_mwh = np.sort(np.random.lognormal(mean=4.0, sigma=spread, size=machines))
    frames.append(
        pd.DataFrame(
            {
                PLANT: plant,
                MACHINE_SHARE: np.concatenate([[0.0], np.arange(1, machines + 1) / machines]),
                ENERGY_SHARE: np.concatenate([[0.0], np.cumsum(annual_mwh) / annual_mwh.sum()]),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
curves = df.dropna(subset=[MACHINE_SHARE, ENERGY_SHARE]).sort_values(MACHINE_SHARE, kind="stable")
groups = list(dict.fromkeys(df[PLANT].dropna()))
gini = {
    plant: 1 - 2 * np.trapezoid(part[ENERGY_SHARE], part[MACHINE_SHARE])
    for plant, part in curves.groupby(PLANT, sort=False)
}
legend_labels = {plant: f"{plant} · Gini {gini[plant]:.2f}" for plant in groups}
colors = {legend_labels[plant]: IMPRINT_PALETTE[i] for i, plant in enumerate(groups)}
curves[PLANT] = curves[PLANT].map(legend_labels)

equality = pd.DataFrame({"x": [0.0], "y": [0.0], "xend": [1.0], "yend": [1.0]})
equality_label = pd.DataFrame(
    {"x": [EQUALITY_LABEL_AT], "y": [EQUALITY_LABEL_AT + EQUALITY_LABEL_LIFT], "label": ["Line of equality"]}
)
percent_breaks = list(np.linspace(0, 1, 6))


def tint(hex_color, share=0.16):
    """Opaque mix of a curve color into the page color, so stacked gaps never blend."""
    mixed = [
        round(int(hex_color[i : i + 2], 16) * share + int(PAGE_BG[i : i + 2], 16) * (1 - share)) for i in (1, 3, 5)
    ]
    return "#" + "".join(f"{value:02X}" for value in mixed)


# Widest gap first, each an opaque tint of its own curve: the area directly above every curve
# (up to the next curve or the diagonal) shows that curve's tint alone
base = ggplot(curves, aes(x=MACHINE_SHARE, y=ENERGY_SHARE))
for plant in sorted(groups, key=gini.get, reverse=True):
    label = legend_labels[plant]
    base = base + geom_ribbon(
        aes(ymin=ENERGY_SHARE, ymax=MACHINE_SHARE),
        data=curves[curves[PLANT] == label],
        fill=tint(colors[label]),
        size=0,
        show_legend=False,
    )

title = "line-lorenz · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

plot = (
    base
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=equality,
        color=INK_MUTED,
        size=1.2,
        linetype="dashed",
        inherit_aes=False,
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=equality_label,
        angle=45,
        size=6,
        color=INK_SOFT,
        fontface="italic",
        inherit_aes=False,
    )
    + geom_line(aes(color=PLANT), size=1.6)
    + geom_point(aes(color=PLANT), size=1.8, show_legend=False)
    + scale_color_manual(values=colors, name="")
    + scale_x_continuous(breaks=percent_breaks, format=".0%", expand=[0.01, 0])
    + scale_y_continuous(breaks=percent_breaks, format=".0%", expand=[0.01, 0])
    + coord_fixed(ratio=1, xlim=[-0.015, 1.015], ylim=[-0.015, 1.015])
    + guides(color=guide_legend(ncol=1, title="Plant electricity use"))
    + labs(title=title, x=f"{MACHINE_SHARE} (%)", y=f"{ENERGY_SHARE} (%)")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        axis_text_x=element_text(angle=0),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        legend_text=element_text(color=INK_SOFT, size=11),
        legend_title=element_text(color=INK, size=12),
        legend_position=[0.03, 0.97],
        legend_justification=[0, 1],
        plot_margin=[10, 30, 10, 10],
    )
)

# Save: a one-panel grid paints the whole square canvas around the fixed-aspect panel
canvas = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))
ggsave(canvas, f"plot-{THEME}.png", path=".", scale=4)
ggsave(canvas, f"plot-{THEME}.html", path=".")
