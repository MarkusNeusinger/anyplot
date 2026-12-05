""" anyplot.ai
ice-basic: Individual Conditional Expectation (ICE) Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-05
"""

import importlib
import os
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor


# Prevent self-import: this file is named pygal.py, which shadows the package.
# Remove the script directory from sys.path before loading the pygal package.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
ICE_COLOR = IMPRINT_PALETTE[0]  # Imprint palette position 1 — ICE lines
PDP_COLOR = IMPRINT_PALETTE[1]  # Imprint palette position 2 — PDP line
PDP_HALO_COLOR = PAGE_BG  # background-colored outline so PDP reads through dense ICE bands

# Columns: set these to your table's column names
SQFT = "Square Footage (sq ft)"  # role: feature_value
PRICE = "Predicted Price ($ thousands)"  # role: prediction
HOUSE = "House"  # role: observation_id

# Data: replace this block with your own table, for example df = pd.read_csv("ice_curves.csv")
# House price predictions from a GradientBoostingRegressor, one row per house and grid point
np.random.seed(42)
n_obs = 50
n_grid = 75  # spec recommends 50-100 grid points

sqft = np.random.normal(1800, 450, n_obs).clip(700, 3600)
bedrooms = np.random.randint(2, 6, n_obs)
location_score = np.random.uniform(0.2, 1.0, n_obs)
price = 100_000 + 130 * sqft + 9_000 * bedrooms + 180_000 * location_score + np.random.normal(0, 18_000, n_obs)

sqft_grid = np.linspace(700, 3600, n_grid)

X = np.column_stack([sqft, bedrooms, location_score])
model = GradientBoostingRegressor(n_estimators=200, max_depth=4, random_state=42)
model.fit(X, price)

ice_curves = np.zeros((n_obs, n_grid))
for i in range(n_obs):
    X_ice = np.tile([sqft[i], bedrooms[i], location_score[i]], (n_grid, 1))
    X_ice[:, 0] = sqft_grid
    ice_curves[i] = model.predict(X_ice) / 1_000  # convert to $K

df = pd.DataFrame(
    {HOUSE: np.repeat(np.arange(1, n_obs + 1), n_grid), SQFT: np.tile(sqft_grid, n_obs), PRICE: ice_curves.ravel()}
)

# Plot: one ICE curve per house over the feature grid, and their average as the PDP
curves = df.pivot_table(index=HOUSE, columns=SQFT, values=PRICE, sort=False)
grid = curves.columns.to_numpy(dtype=float)
n_curves, n_points = curves.shape
pdp_curve = curves.mean(axis=0)

# Style: ICE lines use brand green, PDP uses lavender for contrast; a background-colored
# halo line is drawn just beneath the PDP line so it stays legible where curves converge
colors_tuple = (ICE_COLOR,) * n_curves + (PDP_HALO_COLOR, PDP_COLOR)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=colors_tuple,
    title_font_size=66,  # library-prompt canonical native-pixel sizing for 3200x1800
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,  # ICE lines: thin and semi-transparent so dense stretches read darker
    stroke_opacity=0.3,
)

# pygal's per-path `.reactive` rule sets every line's width and opacity, which beats the
# per-series stroke_style on the series group, so the PDP and its halo get their width
# and full opacity through pygal's inline-CSS option, addressed by series index
pdp_halo_index, pdp_index = n_curves, n_curves + 1
pdp_css = (
    f"inline:.series.serie-{pdp_halo_index} .reactive{{stroke-width:20px !important;stroke-opacity:1 !important}}"
    f".series.serie-{pdp_index} .reactive{{stroke-width:12px !important;stroke-opacity:1 !important}}"
)

# Plot — straight segments between grid points, so tree-model steps are not smoothed past
# legend stays off the bottom: pygal reserves bottom margin proportional to the
# *total* series count (all 51 lines) regardless of which ones carry a legend
# label, so legend_at_bottom here would still reserve ~40% of canvas height for
# a legend that only ever shows 2 rows. The default side legend only reserves
# space for the labels actually rendered.
chart = pygal.Line(
    style=custom_style,
    width=3200,
    height=1800,
    title="ice-basic · python · pygal · anyplot.ai",
    x_title=SQFT,
    y_title=PRICE,
    show_dots=False,
    show_y_guides=True,
    show_x_guides=False,
    css=["file://style.css", "file://graph.css", pdp_css],
    x_label_rotation=30,
    truncate_legend=-1,  # disable truncation — only 2 legend rows are ever shown
)

# x-axis: label about seven grid points, a step taken from the grid size, to avoid crowding
x_labels = [""] * n_points
step = max(1, n_points // 7)
for idx in range(0, n_points, step):
    x_labels[idx] = str(int(grid[idx]))
chart.x_labels = x_labels

# ICE lines — only the first carries a legend label; the rest use title=None
# (not "") so pygal's _legend() skips their row entirely instead of rendering
# one blank entry per curve. A missing prediction is passed as None, a gap in its curve.
chart.add(f"ICE Curves (n={n_curves})", [None if np.isnan(v) else round(float(v), 1) for v in curves.iloc[0]])
for i in range(1, n_curves):
    chart.add(None, [None if np.isnan(v) else round(float(v), 1) for v in curves.iloc[i]])

# PDP line — a wide background-colored halo drawn first, then the bold, fully opaque
# PDP curve on top; the halo keeps the average visible where ICE curves converge into
# dense bands instead of blending into the green mass
pdp_values = [None if np.isnan(v) else round(float(v), 1) for v in pdp_curve]
chart.add(None, pdp_values)
chart.add("PDP (average)", pdp_values)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
