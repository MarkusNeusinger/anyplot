"""anyplot.ai
errorbar-asymmetric: Asymmetric Error Bars Plot
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_errorbar,
    geom_point,
    ggplot,
    labs,
    scale_x_discrete,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first categorical series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column names
ARM = "Treatment arm"  # role: x
EFFECT = "Symptom reduction (%)"  # role: y
ERROR_LOWER = "Lower error (%)"  # role: error_lower
ERROR_UPPER = "Upper error (%)"  # role: error_upper

# Data: clinical trial outcomes with asymmetric 95% confidence intervals
df = pd.DataFrame(
    {
        ARM: ["Placebo", "Ibuprofen", "Duloxetine", "Gabapentin", "Physiotherapy"],
        EFFECT: [5, 28, 42, 35, 18],
        ERROR_LOWER: [8, 6, 5, 12, 9],
        ERROR_UPPER: [7, 10, 8, 6, 14],
    }
)

# Plot
LOWER, UPPER = "lower bound", "upper bound"
df[LOWER] = df[EFFECT] - df[ERROR_LOWER]
df[UPPER] = df[EFFECT] + df[ERROR_UPPER]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(size=12, color=INK),
    plot_caption=element_text(size=8, color=INK_SOFT, ha="right"),
    figure_size=(8, 4.5),
)

plot = (
    ggplot(df, aes(x=ARM, y=EFFECT))
    + geom_errorbar(aes(ymin=LOWER, ymax=UPPER), width=0.25, size=1.0, color=IMPRINT_PALETTE[0])
    + geom_point(size=3, color=IMPRINT_PALETTE[0])
    + scale_x_discrete(limits=df[ARM].unique().tolist())
    + labs(
        title="errorbar-asymmetric · python · plotnine · anyplot.ai",
        caption="Bars show asymmetric 95% confidence interval bounds around each estimate",
    )
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
