""" anyplot.ai
ice-basic: Individual Conditional Expectation (ICE) Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_rug,
    ggplot,
    labs,
    theme,
)
from sklearn.ensemble import GradientBoostingRegressor


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
PDP_COLOR = IMPRINT_PALETTE[1]

# Column constants
FEATURE_VALUE = "House area (sq ft)"  # role: feature_value
PREDICTION = "Predicted price ($000s)"  # role: prediction
OBSERVATION_ID = "observation_id"  # role: observation_id
OBSERVED_VALUE = "Observed house area (sq ft)"  # role: extra

# Data: replace this block with your own table of ICE curves, one row per observation and grid value
np.random.seed(42)
n_obs = 120
n_grid = 60

area = np.random.uniform(600, 4000, n_obs)
bedrooms = np.random.randint(1, 6, n_obs).astype(float)
age_years = np.random.uniform(1, 50, n_obs)
location = np.random.uniform(1, 10, n_obs)

X = np.column_stack([area, bedrooms, age_years, location])
y = area * 120 + bedrooms * 25000 - age_years * 800 + location * 40000 + np.random.normal(0, 25000, n_obs)

model = GradientBoostingRegressor(n_estimators=150, max_depth=3, random_state=42)
model.fit(X, y)

# Vary area across a grid, hold all other features at their observed values
area_grid = np.linspace(area.min(), area.max(), n_grid)
frames = []
for obs_id in range(n_obs):
    X_grid = np.tile(X[obs_id], (n_grid, 1))
    X_grid[:, 0] = area_grid
    frames.append(
        pd.DataFrame(
            {
                OBSERVATION_ID: obs_id,
                FEATURE_VALUE: area_grid,
                PREDICTION: model.predict(X_grid) / 1000,
                OBSERVED_VALUE: area[obs_id],
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot
pdp = df.groupby(FEATURE_VALUE)[PREDICTION].mean().reset_index()
rug = df.drop_duplicates(OBSERVATION_ID)

# PDP label sits above the curve at 75% of the feature range
label_row = pdp.iloc[int(len(pdp) * 0.75)]
label_x = label_row[FEATURE_VALUE]
label_y = label_row[PREDICTION] + 0.05 * (df[PREDICTION].max() - df[PREDICTION].min())

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=12, face="bold"),
    legend_position="none",
    plot_margin=0.05,
)

plot = (
    ggplot(df, aes(x=FEATURE_VALUE, y=PREDICTION, group=OBSERVATION_ID))
    + geom_line(alpha=0.12, color=BRAND, size=0.5)
    + geom_line(data=pdp, mapping=aes(x=FEATURE_VALUE, y=PREDICTION), color=PDP_COLOR, size=2.5, inherit_aes=False)
    + geom_rug(data=rug, mapping=aes(x=OBSERVED_VALUE), color=INK_SOFT, alpha=0.4, sides="b", inherit_aes=False)
    + annotate("text", x=label_x, y=label_y, label="PDP (avg effect)", color=PDP_COLOR, size=7, fontweight="bold")
    + labs(title="ice-basic · python · plotnine · anyplot.ai")
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
