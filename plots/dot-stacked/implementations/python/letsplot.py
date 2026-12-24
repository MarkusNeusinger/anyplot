""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_grid,
    geom_dotplot,
    geom_hline,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Canvas in lets-plot px (scaled 4x on export to 3200 x 1800)
WIDTH, HEIGHT = 800, 450

# Columns: set these to your table's column names
HARDNESS = "Surface hardness (HRC)"  # role: value
FURNACE = "Furnace"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("hardness.csv")
np.random.seed(42)
furnace_a = np.round(np.random.normal(58.6, 1.4, 31))
furnace_b = np.round(np.random.normal(56.4, 1.9, 26))
furnace_b[np.argmin(furnace_b)] = 49  # one gear blank with a soft spot after an interrupted quench
df = pd.DataFrame(
    {
        HARDNESS: np.concatenate([furnace_a, furnace_b]),
        FURNACE: ["Furnace A"] * len(furnace_a) + ["Furnace B"] * len(furnace_b),
    }
)

# Plot: reads only df and the constants above
values = df[HARDNESS].dropna()
groups = list(dict.fromkeys(df[FURNACE].dropna()))
counts = df.groupby(FURNACE, sort=False)[HARDNESS].count()
label_of = {g: f"{g} (n = {counts[g]})" for g in groups}
plot_df = df.dropna(subset=[HARDNESS, FURNACE]).copy()
plot_df[FURNACE] = plot_df[FURNACE].map(label_of)
labels = [label_of[g] for g in groups]

# Bin width: the recording step when values repeat often, otherwise about 25 equal bins
steps = np.diff(np.unique(values))
step = float(steps.min()) if len(steps) else 1.0
coarse = values.nunique() <= 0.6 * len(values)
bin_width = step if coarse else float(np.ceil((values.max() - values.min()) / 25 / step) * step)
x_lo, x_hi = values.min() - 1.5 * bin_width, values.max() + 1.5 * bin_width

# Dot size: one bin wide, narrower where the tallest stack would not fit its band
binned = (
    np.floor((plot_df[HARDNESS] - values.min()) / bin_width + 0.5)
    if coarse
    else np.floor(plot_df[HARDNESS] / bin_width)
)
tallest = int(plot_df.groupby([plot_df[FURNACE], binned]).size().max())
panel_w = WIDTH - 90
band_h = (HEIGHT - 80) / len(groups) - 12 * (len(groups) - 1)
px_per_bin = panel_w * bin_width / (x_hi - x_lo)
dot_size = min(1.0, 0.8 * band_h / (tallest * px_per_bin))

bin_args = {"center": float(values.min())} if coarse else {"boundary": 0.0}
note = "One dot is one gear blank" + ("" if coarse else f" · Bin width: {bin_width:g} HRC")
title = "Gear Blank Hardness by Furnace · dot-stacked · python · letsplot · anyplot.ai"
labels_df = pd.DataFrame({FURNACE: labels, HARDNESS: [x_lo] * len(labels)})

plot = (
    ggplot(plot_df, aes(x=HARDNESS, fill=FURNACE, color=FURNACE))
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.8, tooltips="none")
    + geom_dotplot(
        method="histodot",
        binwidth=bin_width,
        dotsize=dot_size,
        stackratio=1.0,
        color=PAGE_BG,
        stroke=0.3,
        show_legend=False,
        tooltips=layer_tooltips().title(f"@{{{FURNACE}}}").line("dots in stack|@..count.."),
        **bin_args,
    )
    + geom_text(
        aes(x=HARDNESS, label=FURNACE, color=FURNACE),
        data=labels_df,
        y=0,
        hjust=0,
        vjust=1.4,
        size=6,
        fontface="bold",
        inherit_aes=False,
        show_legend=False,
    )
    + facet_grid(y=FURNACE)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=labels)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=labels)
    + scale_x_continuous(limits=[x_lo, x_hi])
    + scale_y_continuous(limits=[-0.12, 1.0], expand=[0, 0])
    + labs(title=title, subtitle=note, x=HARDNESS, y="")
    + ggsize(WIDTH, HEIGHT)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_line(color=GRID, size=0.3),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title_x=element_text(color=INK, size=12),
        axis_text_x=element_text(color=INK_SOFT, size=10),
        axis_line_x=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        axis_title_y=element_blank(),
        axis_text_y=element_blank(),
        axis_line_y=element_blank(),
        plot_title=element_text(color=INK, size=round(16 * min(1.0, 67 / len(title)))),
        plot_subtitle=element_text(color=INK_MUTED, size=11),
        strip_text=element_blank(),
        strip_background=element_blank(),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
