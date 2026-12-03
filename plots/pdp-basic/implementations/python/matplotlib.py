"""anyplot.ai
pdp-basic: Partial Dependence Plot
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-15
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.datasets import make_regression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import partial_dependence


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CI_Z = 1.96  # half-width of the band in standard deviations of the ICE curves

# Columns: set these to your table's column names
AREA = "Living area (m²)"  # role: feature_values
LOT = "Lot size (z-score)"  # role: extra
AGE = "Building age (z-score)"  # role: extra
CENTER = "Distance to center (z-score)"  # role: extra
FLOORS = "Floors (z-score)"  # role: extra
PRICE = "Sale price (thousand USD)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("housing.csv")
features, price = make_regression(n_samples=150, n_features=5, noise=15, random_state=42)
df = pd.DataFrame(features, columns=[AREA, LOT, AGE, CENTER, FLOORS])
df[AREA] = 100 + 30 * df[AREA]
df[PRICE] = 400 + price

# Plot: fit the model, then derive the partial dependence and ICE curves from df
inputs = df.drop(columns=[PRICE])
model = GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42)
model.fit(inputs, df[PRICE])

result = partial_dependence(model, inputs, features=[AREA], kind="both", grid_resolution=80, percentiles=(0, 1))
grid = result["grid_values"][0]
average = result["average"][0]
ice = result["individual"][0]
spread = CI_Z * ice.std(axis=0)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Uncertainty layers sit behind the average
ax.fill_between(
    grid, average - spread, average + spread, color=IMPRINT_PALETTE[0], alpha=0.2, linewidth=0, label="95% band"
)
ax.plot(grid, ice.T, color=IMPRINT_PALETTE[0], alpha=0.2, linewidth=0.6)
ax.plot([], [], color=IMPRINT_PALETTE[0], alpha=0.5, linewidth=1, label="Individual curves (ICE)")
ax.plot(grid, average, color=IMPRINT_PALETTE[0], linewidth=2.5, label="Partial dependence")

# Rug: one short tick per observed value, pinned to the bottom axis edge
ax.plot(
    df[AREA],
    np.zeros(len(df)),
    linestyle="none",
    marker="|",
    markersize=9,
    markeredgewidth=0.6,
    color=INK_SOFT,
    alpha=0.7,
    transform=ax.get_xaxis_transform(),
    clip_on=False,
    label="Observed values",
)

# Style
ax.set_title("pdp-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(AREA, fontsize=10, color=INK)
ax.set_ylabel(f"Partial dependence of {PRICE}", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.margins(x=0.02)

leg = ax.legend(fontsize=8, loc="lower right", frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
