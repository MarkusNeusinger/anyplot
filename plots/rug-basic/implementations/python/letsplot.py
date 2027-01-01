"""anyplot.ai
rug-basic: Basic Rug Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
    geom_density,
    geom_segment,
    ggplot,
    ggsize,
    labs,
    scale_x_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

# Constants
RESPONSE_TIME = "Response Time (ms)"  # role: values

# Data - simulated response times with clusters and gaps (realistic scenario)
np.random.seed(42)
cluster1 = np.random.normal(80, 10, 45)  # Fast responses ~80ms
cluster2 = np.random.normal(180, 20, 35)  # Medium responses ~180ms
cluster3 = np.random.normal(300, 35, 15)  # Slow responses ~300ms
outliers = np.array([420, 480, 540, 610])  # Edge outliers
df = pd.DataFrame({RESPONSE_TIME: np.concatenate([cluster1, cluster2, cluster3, outliers])})

# Plot - density curve with rug marks along x-axis
# lets-plot 4.11.0 has no native geom_rug(); geom_segment draws one vertical
# tick per observation, as tall as a tenth of the density scale.
# Response times start at 0; the axis ends at the next round hundred above the data
x_max = float(np.ceil(df[RESPONSE_TIME].max() / 100) * 100)
rug = pd.DataFrame({"x": df[RESPONSE_TIME], "y": 0.0, "yend": 0.1 / df[RESPONSE_TIME].std()})
plot = (
    ggplot(df, aes(x=RESPONSE_TIME))
    + geom_density(trim=False, fill=BRAND, alpha=0.25, size=1.5, color=BRAND)
    + geom_segment(aes(x="x", xend="x", y="y", yend="yend"), data=rug, color=BRAND, alpha=0.55, size=1.0)
    + labs(y="Density", title="rug-basic · python · letsplot · anyplot.ai")
    + scale_x_continuous(limits=[0, x_max], breaks=list(range(0, int(x_max) + 1, 100)))
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        axis_title=element_text(size=20, color=INK),
        axis_text=element_text(size=16, color=INK_SOFT),
        plot_title=element_text(size=18, color=INK),
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.2),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        plot_margin=[20, 40, 20, 20],
    )
    + ggsize(800, 450)
)

# Save PNG (scale 4x for 3200x1800) and HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
