"""anyplot.ai
ice-basic: Individual Conditional Expectation (ICE) Plot
Library: letsplot 4.11.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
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
    geom_line,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave
from sklearn.ensemble import GradientBoostingRegressor


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "#D0CEC7" if THEME == "light" else "#2E2E2B"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SQFT = "Square Footage (sq ft)"  # role: feature_value
PRICE = "Predicted Price ($K)"  # role: prediction
HOUSE = "House"  # role: observation_id
LOCATION = "Location"  # role: extra

# Data: replace this block with your own table of ICE curves, one row per observation and grid value
np.random.seed(42)
n_obs = 100

sqft = np.random.uniform(800, 3500, n_obs)
bedrooms = np.random.randint(2, 6, n_obs).astype(float)
age = np.random.uniform(1, 50, n_obs)
neighborhood = np.random.choice([0, 1], n_obs)

price = sqft * 150 + bedrooms * 12000 - age * 600 + neighborhood * 75000 + np.random.normal(0, 18000, n_obs)

X = np.column_stack([sqft, bedrooms, age, neighborhood])
model = GradientBoostingRegressor(n_estimators=150, max_depth=3, random_state=42)
model.fit(X, price)

sqft_grid = np.linspace(sqft.min(), sqft.max(), 60)

# ICE curves: every house with its own features, the square footage swept over the grid
X_ice = np.repeat(X, len(sqft_grid), axis=0)
X_ice[:, 0] = np.tile(sqft_grid, n_obs)
df = pd.DataFrame(
    {
        SQFT: X_ice[:, 0],
        PRICE: model.predict(X_ice) / 1000,
        HOUSE: np.repeat(np.arange(n_obs).astype(str), len(sqft_grid)),
        LOCATION: np.repeat(np.where(neighborhood == 1, "Urban", "Suburban"), len(sqft_grid)),
    }
)

# Plot: reads only df and the constants above
# Partial dependence: the average prediction across all houses at each grid value
pdp = df.groupby(SQFT, as_index=False)[PRICE].mean()
groups = sorted(df[LOCATION].dropna().unique())

# theme_minimal() drops the panel border entirely (no top/right box);
# a matched panel_background border color keeps it that way after overriding fill
anyplot_theme = theme_minimal() + theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major_y=element_line(color=GRID_COLOR, size=0.5),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=10),
)

pdp_tooltips = layer_tooltips().line(f"Sqft: @{{{SQFT}}}").line(f"Avg. Price: @{{{PRICE}}} K")

plot = (
    ggplot()
    + geom_line(aes(x=SQFT, y=PRICE, group=HOUSE, color=LOCATION), data=df, alpha=0.15, size=0.8, tooltips="none")
    + scale_color_manual(values={g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)})
    + geom_line(aes(x=SQFT, y=PRICE), data=pdp, color=INK, size=2.5, tooltips=pdp_tooltips)
    + labs(x=SQFT, y=PRICE, title="ice-basic · python · letsplot · anyplot.ai", color=LOCATION)
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
