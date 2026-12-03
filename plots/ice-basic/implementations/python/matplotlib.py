"""anyplot.ai
ice-basic: Individual Conditional Expectation (ICE) Plot
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from sklearn.ensemble import GradientBoostingRegressor


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — ICE individual lines
ACCENT = "#C475FD"  # Imprint palette position 2 — PDP average line
LINE_ALPHA = 0.14 if THEME == "light" else 0.24  # dark page needs denser strokes to read

# Columns: set these to your table's column names
FEATURE = "Square footage (sqft)"  # role: feature_value
PRICE = "Predicted house price ($)"  # role: prediction
HOUSE = "House"  # role: observation_id
OBSERVED = "Observed square footage (sqft)"  # role: extra

# Data: replace this block with your own long table, one row per house and grid value
np.random.seed(42)
n_obs = 120

sqft = np.random.uniform(800, 3500, n_obs)
bedrooms = np.random.choice([2, 3, 4, 5], n_obs, p=[0.15, 0.45, 0.30, 0.10])
age_years = np.random.uniform(1, 40, n_obs)
lot_size = np.random.uniform(3000, 15000, n_obs)
price = sqft * 180 + bedrooms * 12000 - age_years * 1500 + lot_size * 2.5 + np.random.normal(0, 25000, n_obs)

X = np.column_stack([sqft, bedrooms, age_years, lot_size])
model = GradientBoostingRegressor(n_estimators=150, max_depth=4, learning_rate=0.05, random_state=42)
model.fit(X, price)

# ICE curves: vary sqft across a grid, holding the other features at each house's observed values
sqft_grid = np.linspace(sqft.min(), sqft.max(), 70)
ice_matrix = np.zeros((n_obs, len(sqft_grid)))
for j, val in enumerate(sqft_grid):
    X_temp = X.copy()
    X_temp[:, 0] = val
    ice_matrix[:, j] = model.predict(X_temp)

df = pd.DataFrame(
    {
        HOUSE: np.repeat(np.arange(n_obs), len(sqft_grid)),
        FEATURE: np.tile(sqft_grid, n_obs),
        PRICE: ice_matrix.ravel(),
        OBSERVED: np.repeat(sqft, len(sqft_grid)),
    }
)

# Plot: reads only df and the constants above
ice = df.pivot_table(index=HOUSE, columns=FEATURE, values=PRICE, sort=False)
grid = ice.columns.to_numpy()
pdp_line = ice.mean(axis=0).to_numpy()
observed = df.groupby(HOUSE, sort=False)[OBSERVED].first().to_numpy()
n_lines = len(ice)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# ICE individual lines: low alpha so stretches where many lines pile up read darker
for curve in ice.to_numpy():
    ax.plot(grid, curve, color=BRAND, alpha=LINE_ALPHA, linewidth=0.9, zorder=2)

# PDP average line, bold and opaque on top
ax.plot(grid, pdp_line, color=ACCENT, linewidth=3, zorder=5)

# Rug of observed feature values, in the headroom below the lowest curve
y_low, y_high = np.nanmin(ice.to_numpy()), np.nanmax(ice.to_numpy())
y_span = y_high - y_low
ax.set_ylim(y_low - 0.10 * y_span, y_high + 0.04 * y_span)
ax.plot(
    observed,
    np.full(n_lines, y_low - 0.055 * y_span),
    "|",
    color=INK_MUTED,
    alpha=0.5,
    markersize=6,
    markeredgewidth=1.0,
    zorder=3,
)

# Style
title = "House Price by Square Footage · ice-basic · python · matplotlib · anyplot.ai"
ax.set_xlabel(FEATURE, fontsize=10, color=INK)
ax.set_ylabel(PRICE, fontsize=10, color=INK)
ax.set_title(
    title, fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12, fontweight="medium", color=INK
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x:,.0f}"))

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Legend
legend_handles = [
    Line2D([0], [0], color=BRAND, alpha=0.6, linewidth=2, label=f"Individual ICE lines (n={n_lines})"),
    Line2D([0], [0], color=ACCENT, linewidth=3, label="Partial dependence (average)"),
]
leg = ax.legend(handles=legend_handles, fontsize=8, loc="upper left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
