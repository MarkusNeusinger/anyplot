"""anyplot.ai
pdp-basic: Partial Dependence Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from sklearn.datasets import make_regression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import partial_dependence


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 carries the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FEATURE = "Living area (m²)"  # role: feature_values
ICE = "Predicted price (k€)"  # role: ice_curves
SAMPLE = "Observation"  # role: extra
OBSERVED = "Observed feature value"  # role: extra

# Data: replace this block with your own table, one row per observation and grid value
np.random.seed(42)
X, y = make_regression(n_samples=500, n_features=5, noise=15, random_state=42)
X[:, 0] = 110 + 35 * X[:, 0]  # living area in m²
y = 420 + 0.8 * y  # sale price in thousand euros
model = GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42).fit(X, y)
sample = X[::5]
pd_result = partial_dependence(model, sample, features=[0], kind="individual", grid_resolution=80, percentiles=(0, 1))
grid_values = pd_result["grid_values"][0]
ice_curves = pd_result["individual"][0]
df = pd.DataFrame(
    {
        SAMPLE: np.repeat(np.arange(len(sample)), len(grid_values)),
        FEATURE: np.tile(grid_values, len(sample)),
        ICE: ice_curves.ravel(),
        OBSERVED: np.repeat(sample[:, 0], len(grid_values)),
    }
)

# Plot: reads only df and the constants above
ice = df.pivot_table(index=SAMPLE, columns=FEATURE, values=ICE, sort=False)
grid = ice.columns.to_numpy()
pdp = ice.mean(axis=0).to_numpy()
spread = ice.std(axis=0).to_numpy()
observed = df.groupby(SAMPLE, sort=False)[OBSERVED].first().to_numpy()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Individual conditional expectation curves, behind everything else
ax.add_collection(
    LineCollection(
        [np.column_stack([grid, curve]) for curve in ice.to_numpy()],
        colors=IMPRINT_PALETTE[0],
        alpha=0.18,
        linewidths=0.6,
        label="Individual conditional expectation (ICE)",
    )
)
ax.fill_between(
    grid,
    pdp - 1.96 * spread,
    pdp + 1.96 * spread,
    alpha=0.18,
    color=IMPRINT_PALETTE[0],
    linewidth=0,
    label="Mean ± 1.96 SD of ICE curves",
)
ax.plot(grid, pdp, color=IMPRINT_PALETTE[0], linewidth=3, label="Partial dependence (average)")

# Rug of observed feature values along the x axis, in axes fractions for y
ax.plot(
    observed,
    np.full(len(observed), 0.015),
    linestyle="none",
    marker="|",
    markersize=9,
    markeredgewidth=0.8,
    color=INK_SOFT,
    alpha=0.7,
    transform=ax.get_xaxis_transform(),
    label="Observed values (rug)",
)

# Style
ax.autoscale_view()
ax.margins(x=0.02)
ymin, ymax = ax.get_ylim()
ax.set_ylim(ymin, ymax + 0.3 * (ymax - ymin))  # headroom so the legend clears the curves
ax.set_xlabel(FEATURE, fontsize=10, color=INK)
ax.set_ylabel("Partial dependence (average predicted price, k€)", fontsize=10, color=INK)
ax.set_title("pdp-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

leg = ax.legend(fontsize=8, loc="upper left", frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
for text in leg.get_texts():
    text.set_color(INK_SOFT)

ax.grid(True, alpha=0.12, linewidth=0.8, color=INK)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
