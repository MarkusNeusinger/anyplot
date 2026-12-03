"""anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-05-13
"""

import os
import sys


sys.path.pop(0)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.api as sm
from scipy import stats


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the points, 2 for the smoothers, 4 for the Cook's D contours
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
ACCENT = IMPRINT_PALETTE[1]
INFLUENCE = IMPRINT_PALETTE[3]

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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
COOKS_LEVELS = [(0.5, "--"), (1.0, "-")]  # Cook's distance contours the spec asks for
N_LABELED = 3  # most influential observations to label

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESIDUALS = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table, for example df = pd.read_csv("model_diagnostics.csv")
np.random.seed(42)
n = 150
X = np.column_stack([np.random.normal(0, 1, n), np.random.normal(0, 1, n), np.random.uniform(-2, 2, n)])
y = X @ np.array([2.5, -1.8, 0.9]) + 5 + np.random.normal(0, 1.5, n)
y[42] += 12
y[99] -= 10
X[130, 0] = 3.5

model = sm.OLS(y, sm.add_constant(X)).fit()
influence = model.get_influence()
df = pd.DataFrame(
    {
        FITTED: np.asarray(model.fittedvalues),
        RESIDUALS: np.asarray(model.resid),
        STD_RESIDUALS: influence.resid_studentized_internal,
        LEVERAGE: influence.hat_matrix_diag,
        COOKS_D: influence.cooks_distance[0],
    }
)

# Plot: reads only df and the constants above
SQRT_RES = "√|Standardized residuals|"
THEORETICAL = "Theoretical quantiles"
df[SQRT_RES] = np.sqrt(np.abs(df[STD_RESIDUALS]))

# Q-Q table: sorted standardized residuals against normal quantiles, keeping the observation index
qq_order = df[STD_RESIDUALS].sort_values().index
(theoretical_q, sample_q), (qq_slope, qq_intercept, _) = stats.probplot(df[STD_RESIDUALS])
qq = pd.DataFrame({THEORETICAL: theoretical_q, STD_RESIDUALS: sample_q}, index=qq_order)

# Number of model parameters, recovered from D = r² h / (p (1 - h)) so the contours match the table
h, r, d = df[LEVERAGE], df[STD_RESIDUALS], df[COOKS_D]
p = float(np.median((r**2 * h / (1 - h) / d)[d > 0]))

labeled = df[COOKS_D].nlargest(N_LABELED).index

fig, axes = plt.subplots(2, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

point_kws = {"color": BRAND, "alpha": 0.65, "s": 16, "edgecolors": PAGE_BG, "linewidths": 0.25, "zorder": 2}
line_kws = {"color": ACCENT, "linewidth": 1.4, "zorder": 3}


def label_points(ax, table, x, y_col):
    for i in labeled:
        ax.annotate(
            str(i),
            (table.loc[i, x], table.loc[i, y_col]),
            xytext=(3, 2),
            textcoords="offset points",
            fontsize=7,
            color=INK_MUTED,
        )


(ax1, ax2), (ax3, ax4) = axes

# Residuals vs Fitted: LOWESS smoother and zero line
sns.regplot(data=df, x=FITTED, y=RESIDUALS, ax=ax1, lowess=True, ci=None, scatter_kws=point_kws, line_kws=line_kws)
ax1.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.7)
label_points(ax1, df, FITTED, RESIDUALS)
ax1.set_title("Residuals vs Fitted")

# Normal Q-Q: points against the 45-degree reference line
sns.scatterplot(
    data=qq,
    x=THEORETICAL,
    y=STD_RESIDUALS,
    ax=ax2,
    color=BRAND,
    alpha=0.65,
    s=16,
    edgecolor=PAGE_BG,
    linewidth=0.25,
    zorder=2,
)
xr = np.array([qq[THEORETICAL].min(), qq[THEORETICAL].max()])
ax2.plot(xr, qq_slope * xr + qq_intercept, **line_kws)
label_points(ax2, qq, THEORETICAL, STD_RESIDUALS)
ax2.set_title("Normal Q-Q")

# Scale-Location: LOWESS smoother on the square root of |standardized residuals|
sns.regplot(data=df, x=FITTED, y=SQRT_RES, ax=ax3, lowess=True, ci=None, scatter_kws=point_kws, line_kws=line_kws)
label_points(ax3, df, FITTED, SQRT_RES)
ax3.set_title("Scale-Location")

# Residuals vs Leverage: Cook's distance contours mirrored around zero
sns.scatterplot(
    data=df,
    x=LEVERAGE,
    y=STD_RESIDUALS,
    ax=ax4,
    color=BRAND,
    alpha=0.65,
    s=16,
    edgecolor=PAGE_BG,
    linewidth=0.25,
    zorder=2,
)
ax4.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.7)
y_bound = max(df[STD_RESIDUALS].abs().max() * 1.1, 4.0)
lev_rng = np.linspace(max(df[LEVERAGE].min() * 0.5, 1e-4), min(df[LEVERAGE].max() * 1.3, 0.99), 400)
for cd_level, ls in COOKS_LEVELS:
    cd_vals = np.sqrt(cd_level * p * (1 - lev_rng) / lev_rng)
    valid = cd_vals <= y_bound
    ax4.plot(
        lev_rng[valid],
        cd_vals[valid],
        color=INFLUENCE,
        linewidth=1.1,
        linestyle=ls,
        alpha=0.9,
        label=f"Cook's D = {cd_level}",
    )
    ax4.plot(lev_rng[valid], -cd_vals[valid], color=INFLUENCE, linewidth=1.1, linestyle=ls, alpha=0.9)
label_points(ax4, df, LEVERAGE, STD_RESIDUALS)
ax4.set_ylim(-y_bound, y_bound)
ax4.set_title("Residuals vs Leverage")
ax4.legend(fontsize=6.5, loc="lower right", bbox_to_anchor=(1, 0.585), ncol=2, framealpha=0.9)

# Shared panel styling
for ax in axes.ravel():
    ax.set_xlabel(ax.get_xlabel(), fontsize=9)
    ax.set_ylabel(ax.get_ylabel(), fontsize=9)
    ax.set_title(ax.get_title(), fontsize=10, fontweight="medium")
    ax.tick_params(labelsize=7, colors=INK_SOFT)
    ax.margins(y=0.12)
    sns.despine(ax=ax)
    ax.yaxis.grid(True, alpha=0.10, linewidth=0.5, color=INK)
ax4.set_ylim(-y_bound, y_bound)

fig.suptitle("diagnostic-regression-panel · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
