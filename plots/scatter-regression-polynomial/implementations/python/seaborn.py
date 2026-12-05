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

# Imprint palette: points take position 1, the polynomial curve position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DEGREE = 2  # polynomial degree of the fit (the spec's default)

# Columns: set these to your table's column names
NITROGEN = "Nitrogen rate (kg/ha)"  # role: x
YIELD = "Grain yield (t/ha)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("trial.csv")
# Wheat field trial: yield rises with nitrogen, then falls once the dose turns toxic
np.random.seed(42)
n_points = 90
nitrogen = np.linspace(0, 250, n_points)
grain_yield = 4 + 0.08 * nitrogen - 0.00032 * nitrogen**2 + np.random.randn(n_points) * 0.5
df = pd.DataFrame({NITROGEN: nitrogen, YIELD: grain_yield})

# Plot: reads only df and the constants above
# regplot fits internally but doesn't expose the coefficients, so refit for the annotation
valid = df[[NITROGEN, YIELD]].dropna()
coeffs = np.polyfit(valid[NITROGEN], valid[YIELD], DEGREE)
poly = np.poly1d(coeffs)
ss_res = np.sum((valid[YIELD] - poly(valid[NITROGEN])) ** 2)
ss_tot = np.sum((valid[YIELD] - valid[YIELD].mean()) ** 2)
r2 = 1 - ss_res / ss_tot

# Vertex of the fitted parabola, marked only when it lies inside the data's range
a, b, c = coeffs
x_peak = -b / (2 * a)
has_peak = a < 0 and df[NITROGEN].min() < x_peak < df[NITROGEN].max()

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

# regplot draws the scatter, the polynomial curve and a bootstrapped 95% band in one call
sns.regplot(
    data=df,
    x=NITROGEN,
    y=YIELD,
    order=DEGREE,
    ci=95,
    ax=ax,
    scatter_kws={"s": 75, "alpha": 0.6, "color": IMPRINT_PALETTE[0], "edgecolor": PAGE_BG, "linewidths": 0.5},
    line_kws={"color": IMPRINT_PALETTE[1], "linewidth": 3},
)

# regplot doesn't label its artists, so build the legend from proxy handles
legend_handles = [
    Line2D(
        [0],
        [0],
        marker="o",
        color="none",
        markerfacecolor=IMPRINT_PALETTE[0],
        markeredgecolor=PAGE_BG,
        markersize=9,
        alpha=0.6,
        label="Field plots",
    ),
    Line2D([0], [0], color=IMPRINT_PALETTE[1], linewidth=3, label=f"Polynomial fit (degree {DEGREE})"),
    Patch(
        facecolor=IMPRINT_PALETTE[1],
        alpha=0.35,
        edgecolor=IMPRINT_PALETTE[1],
        linewidth=0.8,
        label="95% confidence band",
    ),
]
ax.legend(
    handles=legend_handles, fontsize=8, loc="upper left", framealpha=0.9, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)

# Ring the fitted optimum, with its label above the arch where the plot is empty
if has_peak:
    y_peak = poly(x_peak)
    ax.plot(
        [x_peak], [y_peak], marker="o", markersize=7, markerfacecolor="none", markeredgecolor=INK, markeredgewidth=1.5
    )
    ax.annotate(
        f"Optimum ≈ {x_peak:.0f} kg/ha",
        xy=(x_peak, y_peak),
        xytext=(0, 18),
        textcoords="offset points",
        ha="center",
        fontsize=8,
        color=INK_SOFT,
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.8},
    )

# Equation and R² in an elevated panel
terms = [f"{a:.5f}x²", f"{abs(b):.3f}x", f"{abs(c):.2f}"]
signs = ["+" if b >= 0 else "-", "+" if c >= 0 else "-"]
equation = f"y = {terms[0]} {signs[0]} {terms[1]} {signs[1]} {terms[2]}"
ax.annotate(
    f"{equation}\nR² = {r2:.3f}",
    xy=(0.97, 0.97),
    xycoords="axes fraction",
    fontsize=9,
    verticalalignment="top",
    horizontalalignment="right",
    bbox={"boxstyle": "round,pad=0.6", "facecolor": ELEVATED_BG, "alpha": 0.9, "edgecolor": INK_SOFT, "linewidth": 1},
)

# Style
ax.set_xlabel(NITROGEN, fontsize=10, color=INK)
ax.set_ylabel(YIELD, fontsize=10, color=INK)
ax.set_title(
    "scatter-regression-polynomial · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
