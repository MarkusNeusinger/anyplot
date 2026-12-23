""" anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_abline,
    geom_point,
    ggplot,
    guide_colorbar,
    labs,
    scale_color_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.stats import gaussian_kde


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks, low → high density
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
MEASURED_WEAR = "Measured flank wear, microscope (µm)"  # role: x
PREDICTED_WEAR = "Predicted flank wear, virtual sensor (µm)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("tool_wear.csv")
np.random.seed(42)
n_core, n_fringe = 3400, 200
measured_core = np.random.gamma(shape=6.0, scale=14.0, size=n_core) + 20
predicted_core = measured_core * np.random.normal(1.0, 0.06, n_core) + np.random.normal(0, 5, n_core)
measured_fringe = np.random.uniform(20, 260, n_fringe)
predicted_fringe = measured_fringe * np.random.lognormal(0.0, 0.15, n_fringe)
df = pd.DataFrame(
    {
        MEASURED_WEAR: np.concatenate([measured_core, measured_fringe]),
        PREDICTED_WEAR: np.concatenate([predicted_core, predicted_fringe]),
    }
)

# Plot: reads only df and the constants above
points = df.dropna(subset=[MEASURED_WEAR, PREDICTED_WEAR]).copy()
xy = points[[MEASURED_WEAR, PREDICTED_WEAR]].to_numpy(dtype=float)
scaled = (xy - xy.mean(axis=0)) / xy.std(axis=0)
density = gaussian_kde(scaled.T)(scaled.T)
points["density"] = density / density.max()
points = points.sort_values("density")

low = np.nanmin(xy)
high = np.nanmax(xy)
pad = 0.03 * (high - low)
limits = (low - pad, high + pad)
label_at = np.nanquantile(xy, 0.995)

title = "scatter-density · python · plotnine · anyplot.ai"

plot = (
    ggplot(points, aes(x=MEASURED_WEAR, y=PREDICTED_WEAR, color="density"))
    + geom_abline(intercept=0, slope=1, color=INK_SOFT, linetype="dashed", size=0.6)
    + annotate(
        "text",
        x=label_at,
        y=label_at,
        label="1:1 line",
        color=INK_SOFT,
        size=9,
        ha="right",
        va="bottom",
        nudge_x=-0.012 * (high - low),
        nudge_y=0.012 * (high - low),
        angle=45,
    )
    + geom_point(size=1.1, stroke=0)
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        limits=(0, 1),
        breaks=[0, 0.25, 0.5, 0.75, 1.0],
        guide=guide_colorbar(nbin=200),
    )
    + scale_x_continuous(limits=limits)
    + scale_y_continuous(limits=limits)
    + coord_fixed(ratio=1)
    + labs(title=title, color="Point density (KDE, relative)")
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="bottom",
        legend_direction="horizontal",
        legend_title_position="top",
        legend_key_width=140,
        legend_key_height=7,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
