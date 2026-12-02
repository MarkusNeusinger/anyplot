"""anyplot.ai
strip-basic: Basic Strip Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_point,
    ggplot,
    labs,
    position_jitter,
    scale_fill_manual,
    scale_x_discrete,
    stat_summary,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TREATMENT = "Treatment Group"  # role: category
RESPONSE_TIME = "Response Time (seconds)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("responses.csv")
np.random.seed(42)
distributions = {
    "Placebo": {"mean": 45, "std": 12, "n": 40},
    "Low dose": {"mean": 32, "std": 8, "n": 45},
    "Medium dose": {"mean": 28, "std": 10, "n": 42},
    "High dose": {"mean": 25, "std": 6, "n": 38},
}
rows = []
for treatment, params in distributions.items():
    times = np.clip(np.random.normal(params["mean"], params["std"], params["n"]), 5, 80)
    rows.extend((treatment, time) for time in times)
df = pd.DataFrame(rows, columns=[TREATMENT, RESPONSE_TIME])

# Plot
groups = df[TREATMENT].unique().tolist()
plot = (
    ggplot(df, aes(x=TREATMENT, y=RESPONSE_TIME))
    + geom_point(
        aes(fill=TREATMENT),
        position=position_jitter(width=0.25, height=0, random_state=42),
        color=PAGE_BG,
        stroke=0.3,
        size=2.5,
        alpha=0.65,
    )
    + stat_summary(fun_y=np.mean, fun_ymin=np.mean, fun_ymax=np.mean, geom="crossbar", width=0.4, color=INK, size=0.4)
    + scale_x_discrete(limits=groups)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + labs(title="strip-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.20),
        panel_grid_minor=element_line(color=INK, size=0.15, alpha=0.08),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=18, weight="bold"),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
