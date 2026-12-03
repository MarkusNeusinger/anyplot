"""anyplot.ai
area-stacked-confidence: Stacked Area Chart with Confidence Bands
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-18
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_ribbon,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: x
SOURCE = "Energy source"  # role: category
VALUES = ["Energy consumption (TWh)"]  # role: y
LOWERS = ["Lower bound (TWh)"]  # role: y_lower
UPPERS = ["Upper bound (TWh)"]  # role: y_upper

# Data: replace this block with your own table, for example df = pd.read_csv("energy.csv")
# One row per quarter and source: its own value and 90% bounds, not yet stacked.
np.random.seed(42)
quarters = np.arange(1, 21)  # 20 quarters (5 years)
base = {
    "Solar": 50 + quarters * 3 + np.random.randn(20) * 2,
    "Wind": 80 + quarters * 2.5 + np.random.randn(20) * 3,
    "Hydro": 120 + quarters * 0.5 + np.random.randn(20) * 2,
}
half_width = {"Solar": 8, "Wind": 10, "Hydro": 6}
uncertainty_factor = 1 + quarters * 0.08  # forecast uncertainty grows over time
df = pd.concat(
    [
        pd.DataFrame(
            {
                QUARTER: quarters,
                SOURCE: name,
                VALUES[0]: values,
                LOWERS[0]: values - half_width[name] * uncertainty_factor,
                UPPERS[0]: values + half_width[name] * uncertainty_factor,
            }
        )
        for name, values in base.items()
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
STACK_BOTTOM = "stack bottom"
STACK_TOP = "stack top"
BAND_LOW = "band low"
BAND_HIGH = "band high"
BAND_GROUP = "band group"

sources = df[SOURCE].unique().tolist()
table = df.pivot_table(index=QUARTER, columns=SOURCE, values=VALUES[0], sort=False)[sources]
below_lower = table - df.pivot_table(index=QUARTER, columns=SOURCE, values=LOWERS[0], sort=False)[sources]
above_upper = df.pivot_table(index=QUARTER, columns=SOURCE, values=UPPERS[0], sort=False)[sources] - table
stack_top = table.cumsum(axis=1)

stacked = pd.concat(
    [
        pd.DataFrame(
            {
                QUARTER: table.index,
                SOURCE: name,
                STACK_BOTTOM: (stack_top[name] - table[name]).to_numpy(),
                STACK_TOP: stack_top[name].to_numpy(),
                BAND_LOW: (stack_top[name] - below_lower[name]).to_numpy(),
                BAND_HIGH: (stack_top[name] + above_upper[name]).to_numpy(),
                BAND_GROUP: f"{name} 90% CI",
            }
        )
        for name in sources
    ],
    ignore_index=True,
)
stacked[SOURCE] = pd.Categorical(stacked[SOURCE], categories=sources, ordered=True)


def lighten(color, share):
    """Mix a hex color with white."""
    rgb = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * share):02X}" for c in rgb)


layer_colors = {name: IMPRINT_PALETTE[i] for i, name in enumerate(sources)}
band_colors = {f"{name} 90% CI": lighten(IMPRINT_PALETTE[i], 0.45) for i, name in enumerate(sources)}

anyplot_theme = theme(
    figure_size=(8, 4.5),
    text=element_text(size=7),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(color=INK, size=12),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=9),
)

plot = (
    ggplot(stacked, aes(x=QUARTER))
    # Stacked layers first, then each 90% band as a lighter, semi-transparent shade on the layer's edge
    + geom_ribbon(aes(ymin=STACK_BOTTOM, ymax=STACK_TOP, fill=SOURCE), alpha=0.7)
    + geom_ribbon(aes(ymin=BAND_LOW, ymax=BAND_HIGH, fill=BAND_GROUP), alpha=0.5)
    + geom_line(aes(y=STACK_TOP, color=SOURCE), size=1.0)
    + scale_fill_manual(values={**layer_colors, **band_colors}, breaks=sources, name=f"{SOURCE}\n(bands: 90% CI)")
    + scale_color_manual(values=layer_colors, guide=None)
    + labs(x=QUARTER, y=VALUES[0], title="area-stacked-confidence · python · plotnine · anyplot.ai")
    + scale_x_continuous(breaks=df[QUARTER][::2].tolist())
    + theme_minimal()
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
