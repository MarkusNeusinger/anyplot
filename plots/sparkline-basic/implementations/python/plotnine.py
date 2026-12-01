""" anyplot.ai
sparkline-basic: Basic Sparkline
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    ggplot,
    labs,
    scale_color_manual,
    theme,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — brand green is the single data series; the two extremes
# read as a red/blue divergence (low extreme → matte red, high extreme → blue).
BRAND = "#009E73"  # Imprint position 1 — always the first series
LOW = "#AE3030"  # Imprint position 5 — semantic anchor for the minimum
HIGH = "#4467A3"  # Imprint position 3 — the maximum (high extreme)

# Columns: set these to your table's column names
DAY = "Day"  # role: extra
SALES = "Daily sales"  # role: values
POINT_TYPE = "Point type"  # role: extra
FILL_BASE = "Fill baseline"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
# Simulated daily sales trend with seasonality and noise
np.random.seed(42)
n_points = 50

trend = np.linspace(0, 3, n_points)
seasonal = 2 * np.sin(np.linspace(0, 4 * np.pi, n_points))
noise = np.random.randn(n_points) * 0.8
sales = 100 + trend * 10 + seasonal * 5 + noise * 3

df = pd.DataFrame({DAY: range(n_points), SALES: sales})

# Plot: reads only df and the constants above
# Baseline for the subtle area fill: just below the lowest value so the tinted
# band hugs the line rather than swelling from a zero baseline.
df[FILL_BASE] = df[SALES].min() - (df[SALES].max() - df[SALES].min()) * 0.15

# Highlight the min, max, and the two endpoints for reference
min_idx = int(df[SALES].idxmin())
max_idx = int(df[SALES].idxmax())
last_idx = len(df) - 1

highlight_df = df.loc[[min_idx, max_idx, 0, last_idx]].copy()
highlight_df[POINT_TYPE] = ["min", "max", "endpoint", "endpoint"]

# Minimal sparkline: subtle area fill, thin brand line, highlighted
# extremes/endpoints. The ribbon adds quiet storytelling without chrome.
plot = (
    ggplot(df, aes(x=DAY, y=SALES))
    + geom_ribbon(aes(ymin=FILL_BASE, ymax=SALES), fill=BRAND, alpha=0.12)
    + geom_line(color=BRAND, size=1.3)
    + geom_point(data=highlight_df, mapping=aes(x=DAY, y=SALES, color=POINT_TYPE), size=4.5)
    + scale_color_manual(values={"min": LOW, "max": HIGH, "endpoint": INK_MUTED})
    + labs(title="sparkline-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(8, 4.5),
        # Wide, short sparkline strip (4:1) instead of filling the 16:9 canvas
        aspect_ratio=0.25,
        # Strip all chart chrome for the pure sparkline aesthetic
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, ha="center", color=INK),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
