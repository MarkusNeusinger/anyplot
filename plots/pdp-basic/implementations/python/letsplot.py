""" anyplot.ai
pdp-basic: Partial Dependence Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 82/100 | Updated: 2026-12-18
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *
from sklearn.datasets import make_regression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import partial_dependence


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BAND_LOW, BAND_HIGH = 0.10, 0.90  # the band spans the 10th to the 90th percentile of the predictions across samples
PD_NAME = "Partial dependence (average)"

# Columns: set these to your table's column names
FEATURE = "Temperature (standardized)"  # role: feature_values
PARTIAL_DEPENDENCE = "Partial dependence (predicted demand, kWh)"  # role: partial_dependence
CI_LOWER = "10th percentile"  # role: ci_lower
CI_UPPER = "90th percentile"  # role: ci_upper

# Data: replace this block with your own table, one row per grid value,
# for example df = pd.read_csv("partial_dependence.csv")
X, y = make_regression(n_samples=500, n_features=5, noise=20, random_state=42)
y = 250 + 0.6 * y  # shift and scale the raw target to an energy demand in kWh
model = GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42)
model.fit(X, y)

rng = np.random.default_rng(42)
sample = rng.choice(len(X), size=100, replace=False)
pdp_result = partial_dependence(model, X[sample], features=[0], kind="both", grid_resolution=80)
ice_curves = pdp_result["individual"][0]

df = pd.DataFrame(
    {
        FEATURE: pdp_result["grid_values"][0],
        PARTIAL_DEPENDENCE: ice_curves.mean(axis=0),
        CI_LOWER: np.quantile(ice_curves, BAND_LOW, axis=0),
        CI_UPPER: np.quantile(ice_curves, BAND_HIGH, axis=0),
    }
)

# Plot: reads only df and the constants above
band_name = f"{int(BAND_LOW * 100)}-{int(BAND_HIGH * 100)}th percentile band"
curve = df.assign(Band=band_name, Element=PD_NAME)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT, size=0.3),
    plot_title=element_text(color=INK, size=16, face="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=10),
    legend_position="top",
    legend_direction="horizontal",
)

plot = (
    ggplot(curve)
    + geom_ribbon(aes(x=FEATURE, ymin=CI_LOWER, ymax=CI_UPPER, fill="Band"), alpha=0.3, size=0)
    + geom_line(aes(x=FEATURE, y=PARTIAL_DEPENDENCE, color="Element"), size=1.6)
    + scale_color_manual(values={PD_NAME: IMPRINT_PALETTE[0]}, name="")
    + scale_fill_manual(values={band_name: IMPRINT_PALETTE[1]}, name="")
    + guides(fill=guide_legend(override_aes={"alpha": 0.3, "color": "rgba(0,0,0,0)"}))
    + labs(x=FEATURE, y=PARTIAL_DEPENDENCE, title="pdp-basic · python · letsplot · anyplot.ai")
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
