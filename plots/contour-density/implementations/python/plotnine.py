"""anyplot.ai
contour-density: Density Contour Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    after_stat,
    element_line,
    element_rect,
    element_text,
    geom_density_2d,
    geom_point,
    ggplot,
    labs,
    scale_color_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    stat_density_2d,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Imprint sequential ramp for marks: (position, hex) stops, low -> high density
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
TEMPERATURE = "Reactor temperature (°C)"  # role: x
PRESSURE = "Vessel pressure (kPa)"  # role: y

# Data - bivariate distribution with three clusters
np.random.seed(42)
x1 = np.random.normal(50, 8, 300)
y1 = np.random.normal(45, 10, 300)
x2 = np.random.normal(75, 6, 200)
y2 = np.random.normal(70, 7, 200)
x3 = np.random.normal(30, 5, 100)
y3 = np.random.normal(75, 5, 100)

df = pd.DataFrame({TEMPERATURE: np.concatenate([x1, x2, x3]), PRESSURE: np.concatenate([y1, y2, y3])})

# Plot: the KDE grid spans the scale limits, so padding them lets the outer contours close inside the panel
PAD = 0.2
x_lim = (df[TEMPERATURE].min() - PAD * np.ptp(df[TEMPERATURE]), df[TEMPERATURE].max() + PAD * np.ptp(df[TEMPERATURE]))
y_lim = (df[PRESSURE].min() - PAD * np.ptp(df[PRESSURE]), df[PRESSURE].max() + PAD * np.ptp(df[PRESSURE]))
plot = (
    ggplot(df, aes(x=TEMPERATURE, y=PRESSURE))
    + geom_density_2d(aes(color=after_stat("level")), stat=stat_density_2d(levels=12), size=0.8)
    + geom_point(alpha=0.15, size=1.5, color=INK_SOFT)
    + scale_color_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], name="Density")
    + scale_x_continuous(limits=x_lim, expand=(0, 0))
    + scale_y_continuous(limits=y_lim, expand=(0, 0))
    + labs(title="contour-density · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.15, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.1, alpha=0.05),
        axis_line=element_line(color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=10, color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
