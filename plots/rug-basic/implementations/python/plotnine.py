"""anyplot.ai
rug-basic: Basic Rug Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
    geom_density,
    geom_rug,
    ggplot,
    labs,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TITLE = "rug-basic · python · plotnine · anyplot.ai"

RESPONSE_TIME = "Response Time (ms)"  # role: values

# Data - simulated response times with realistic clustering and gaps
np.random.seed(42)
cluster1 = np.random.normal(150, 20, 40)
cluster2 = np.random.normal(280, 35, 30)
cluster3 = np.random.normal(450, 50, 20)
outliers = np.array([620, 680, 750, 820])
df = pd.DataFrame({RESPONSE_TIME: np.concatenate([cluster1, cluster2, cluster3, outliers])})

# Plot
anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major_x=element_blank(),
    panel_grid_minor_x=element_blank(),
    panel_grid_major_y=element_blank(),
    panel_grid_minor_y=element_blank(),
    panel_border=element_blank(),
    axis_line_x=element_line(color=INK_SOFT, size=0.5),
    axis_title_x=element_text(size=10, color=INK),
    axis_title_y=element_blank(),
    axis_text_x=element_text(size=8, color=INK_SOFT),
    axis_text_y=element_blank(),
    axis_ticks_major_y=element_blank(),
    plot_title=element_text(size=11, color=INK),
    plot_subtitle=element_text(size=8, color=INK_SOFT),
)

plot = (
    ggplot(df, aes(x=RESPONSE_TIME))
    + geom_density(
        clip=(0, 970), cut=10, adjust=0.6, fill=IMPRINT_PALETTE[0], color=IMPRINT_PALETTE[0], alpha=0.3, size=1.0
    )
    + geom_rug(alpha=0.6, sides="b", size=0.8, color=IMPRINT_PALETTE[0])
    + scale_x_continuous(limits=(0, 1000), breaks=range(0, 1001, 200), expand=(0.01, 0))
    + labs(y="", title=TITLE, subtitle=f"{len(df)} API calls — three latency clusters with a sparse slow-response tail")
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
