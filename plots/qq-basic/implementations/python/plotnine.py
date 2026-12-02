"""anyplot.ai
qq-basic: Basic Q-Q Plot
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    ggplot,
    labs,
    stat_qq,
    stat_qq_line,
    theme,
    theme_minimal,
)


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"

# Columns: set these to your table's column names
SAMPLE = "Cycle time (seconds)"  # role: sample

# Data: replace this block with your own table, for example df = pd.read_csv("cycle_times.csv")
# Assembly-line cycle times: most parts finish near the 48 s target, a rework
# subset runs slower and gives the heavy right tail.
np.random.seed(42)
cycle_time = np.concatenate([np.random.randn(80) * 6 + 48, np.random.randn(20) * 8 + 68])
df = pd.DataFrame({SAMPLE: cycle_time})

# Plot: reads only df and the constants above
plot = (
    ggplot(df, aes(sample=SAMPLE))
    + stat_qq_line(color=INK_SOFT, size=1.2, linetype="dashed")
    + stat_qq(color=BRAND, alpha=0.55, size=2.2)
    + labs(
        x="Theoretical Quantiles (Standard Normal)",
        y=f"Sample Quantiles: {SAMPLE}",
        title="qq-basic · python · plotnine · anyplot.ai",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=12),
        axis_line=element_line(color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
