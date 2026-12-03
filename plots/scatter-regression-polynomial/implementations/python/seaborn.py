"""anyplot.ai
scatter-regression-polynomial: Scatter Plot with Polynomial Regression
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first series BRAND, second the polynomial curve
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
ACCENT = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
BUILDING_AGE = "Building Age (years)"  # role: x
EFFICIENCY = "Energy Efficiency Score"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("buildings.csv")
# Building age vs energy efficiency: a quadratic relationship that peaks at ~12 years
np.random.seed(42)
n_points = 90
age = np.linspace(0, 25, n_points)
df = pd.DataFrame({BUILDING_AGE: age, EFFICIENCY: -0.4 * age**2 + 9.6 * age + 65 + np.random.randn(n_points) * 4})

# Plot: reads only df and the constants above
complete = df[[BUILDING_AGE, EFFICIENCY]].dropna()  # a missing value drops its row from the fit
x = complete[BUILDING_AGE].to_numpy()
y = complete[EFFICIENCY].to_numpy()

# Coefficients + R² for the annotation (regplot fits internally for the drawn
# curve/band but does not expose the fitted params, so recompute here)
coeffs = np.polyfit(x, y, 2)
poly = np.poly1d(coeffs)
ss_res = np.sum((y - poly(x)) ** 2)
ss_tot = np.sum((y - np.mean(y)) ** 2)
r2 = 1 - (ss_res / ss_tot)
a, b, c = coeffs

# Vertex of the fitted parabola: the "diminishing returns" peak the spec calls out
x_peak = -b / (2 * a)
y_peak = poly(x_peak)

# Plot setup with theme-adaptive styling
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Distinctive seaborn feature: regplot's built-in polynomial fit (order=2)
# draws the scatter, the degree-2 curve, and a bootstrapped 95% CI band in
# a single statistically-aware call, rather than hand-rolling numpy fill_between.
sns.regplot(
    data=df,
    x=BUILDING_AGE,
    y=EFFICIENCY,
    order=2,
    ci=95,
    ax=ax,
    scatter_kws={"s": 75, "alpha": 0.6, "color": BRAND, "edgecolor": PAGE_BG, "linewidths": 0.5},
    line_kws={"color": ACCENT, "linewidth": 3},
)

# regplot doesn't label its artists — build a legend from proxy handles
legend_handles = [
    Line2D(
        [0],
        [0],
        marker="o",
        color="none",
        markerfacecolor=BRAND,
        markeredgecolor=PAGE_BG,
        markersize=9,
        alpha=0.6,
        label="Building Data",
    ),
    Line2D([0], [0], color=ACCENT, linewidth=3, label="Polynomial Fit (degree 2)"),
    Patch(facecolor=ACCENT, alpha=0.35, edgecolor=ACCENT, linewidth=0.8, label="95% Confidence Band"),
]
ax.legend(
    handles=legend_handles, fontsize=8, loc="upper left", framealpha=0.9, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)

# Callout at the curve's vertex — reinforces the "diminishing returns" story
ax.plot([x_peak], [y_peak], marker="o", markersize=7, markerfacecolor="none", markeredgecolor=INK, markeredgewidth=1.5)
ax.annotate(
    "Peak efficiency",
    xy=(x_peak, y_peak),
    xytext=(0, -90),
    ha="center",
    textcoords="offset points",
    fontsize=8,
    color=INK_SOFT,
    arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.8},
)

# Equation and R² annotation with theme-adaptive box
sign_b = "+" if b >= 0 else "-"
sign_c = "+" if c >= 0 else "-"
equation = f"y = {a:.2f}x² {sign_b} {abs(b):.2f}x {sign_c} {abs(c):.2f}"
annotation_text = f"{equation}\nR² = {r2:.3f}"
ax.annotate(
    annotation_text,
    xy=(0.97, 0.97),
    xycoords="axes fraction",
    fontsize=9,
    verticalalignment="top",
    horizontalalignment="right",
    bbox={"boxstyle": "round,pad=0.6", "facecolor": ELEVATED_BG, "alpha": 0.9, "edgecolor": INK_SOFT, "linewidth": 1},
)

# Labels and title
ax.set_xlabel(BUILDING_AGE, fontsize=10, color=INK)
ax.set_ylabel(EFFICIENCY, fontsize=10, color=INK)
ax.set_title(
    "scatter-regression-polynomial · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Grid styling
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Spine visibility (L-shaped default)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
