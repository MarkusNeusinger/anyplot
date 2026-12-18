"""anyplot.ai
pdp-basic: Partial Dependence Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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

# Imprint palette: position 1 carries the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FEATURE = "House size (m²)"  # role: feature_values
PD = "Partial dependence (avg. price, thousand USD)"  # role: partial_dependence
LOWER = "Lower bound (mean - 1.96 SD)"  # role: ci_lower
UPPER = "Upper bound (mean + 1.96 SD)"  # role: ci_upper

# Data: replace this block with your own table, one row per grid value, for example df = pd.read_csv("pdp.csv")
np.random.seed(42)
X, y = make_regression(n_samples=500, n_features=5, noise=15, random_state=42)
X[:, 0] = 120 + 35 * X[:, 0]  # standardized feature -> house size in m²
y = 450 + 0.8 * y  # target -> price in thousand USD
model = GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42).fit(X, y)
pd_result = partial_dependence(model, X[::5], features=[0], kind="individual", grid_resolution=80, percentiles=(0, 1))
ice_curves = pd_result["individual"][0]
mean_curve = ice_curves.mean(axis=0)
spread = 1.96 * ice_curves.std(axis=0)
df = pd.DataFrame(
    {FEATURE: pd_result["grid_values"][0], PD: mean_curve, LOWER: mean_curve - spread, UPPER: mean_curve + spread}
)

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Confidence band behind the partial dependence line
ax.fill_between(
    df[FEATURE],
    df[LOWER],
    df[UPPER],
    alpha=0.18,
    color=IMPRINT_PALETTE[0],
    linewidth=0,
    label="Mean ± 1.96 SD across the sample",
)
ax.plot(df[FEATURE], df[PD], color=IMPRINT_PALETTE[0], linewidth=3, label="Partial dependence (average)")

# Style
ax.margins(x=0.02)
ax.set_xlabel(FEATURE, fontsize=10, color=INK)
ax.set_ylabel(PD, fontsize=10, color=INK)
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
