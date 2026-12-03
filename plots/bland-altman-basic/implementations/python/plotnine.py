""" anyplot.ai
bland-altman-basic: Bland-Altman Agreement Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-03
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
    geom_hline,
    geom_point,
    geom_text,
    ggplot,
    ggsave,
    labs,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: single series, brand green
BRAND = "#009E73"

# Constants
LIMIT_SD = 1.96  # 95% limits of agreement

# Columns: set these to your table's column names
METHOD1 = "Oscillometric (mmHg)"  # role: method1
METHOD2 = "Auscultatory (mmHg)"  # role: method2
MEAN = "Mean of Both Devices (mmHg)"  # role: extra
DIFFERENCE = "Difference (Oscillometric - Auscultatory, mmHg)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("readings.csv")
np.random.seed(42)
method1 = np.random.normal(loc=130, scale=15, size=100)
method2 = method1 + np.random.normal(loc=2, scale=8, size=100)
df = pd.DataFrame({METHOD1: method1, METHOD2: method2})

# Plot: reads only df and the constants above
pairs = df.copy()
pairs[MEAN] = (df[METHOD1] + df[METHOD2]) / 2
pairs[DIFFERENCE] = df[METHOD1] - df[METHOD2]
mean_diff = pairs[DIFFERENCE].mean()
sd_diff = pairs[DIFFERENCE].std(ddof=1)
lines = pd.DataFrame(
    {
        "y": [mean_diff, mean_diff + LIMIT_SD * sd_diff, mean_diff - LIMIT_SD * sd_diff],
        "label": [
            f"Mean: {mean_diff:.2f}",
            f"+{LIMIT_SD} SD: {mean_diff + LIMIT_SD * sd_diff:.2f}",
            f"-{LIMIT_SD} SD: {mean_diff - LIMIT_SD * sd_diff:.2f}",
        ],
        "linetype": ["solid", "dashed", "dashed"],
        "nudge": [1, 1, -1],
    }
)
lines["x"] = pairs[MEAN].min()
lines["y_text"] = lines["y"] + lines["nudge"] * 0.05 * (pairs[DIFFERENCE].max() - pairs[DIFFERENCE].min())

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    panel_border=element_blank(),
    axis_line_x=element_line(color=INK_SOFT, size=0.8),
    axis_line_y=element_line(color=INK_SOFT, size=0.8),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    plot_title=element_text(size=12, color=INK),
    figure_size=(8, 4.5),
)

plot = (
    ggplot(pairs, aes(x=MEAN, y=DIFFERENCE))
    + geom_point(color=ELEVATED_BG, fill=BRAND, stroke=0.35, size=3.0, alpha=0.7)
    + geom_hline(aes(yintercept="y"), data=lines.iloc[:1], color=INK_SOFT, linetype="solid", size=1)
    + geom_hline(aes(yintercept="y"), data=lines.iloc[1:], color=INK_SOFT, linetype="dashed", size=0.8, alpha=0.7)
    + geom_text(aes(x="x", y="y_text", label="label"), data=lines, size=9, color=INK_SOFT, ha="left")
    + labs(title="bland-altman-basic · python · plotnine · anyplot.ai")
    + anyplot_theme
)

ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5)
