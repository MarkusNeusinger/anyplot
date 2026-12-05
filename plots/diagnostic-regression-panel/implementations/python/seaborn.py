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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
N_LABELED = 3  # most influential observations labeled in every panel

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESIDUALS = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table, for example df = pd.read_csv("model_diagnostics.csv")
np.random.seed(42)
n_obs = 150
X = np.column_stack([np.random.normal(0, 1, n_obs), np.random.normal(0, 1, n_obs), np.random.uniform(-2, 2, n_obs)])
y = X @ np.array([2.5, -1.8, 0.9]) + 5 + np.random.normal(0, 1.5, n_obs)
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
top_idx = df[COOKS_D].nlargest(N_LABELED).index
df["sqrt_abs_res"] = np.sqrt(df[STD_RESIDUALS].abs())
SQRT_ABS = "√|Standardized residuals|"
df = df.rename(columns={"sqrt_abs_res": SQRT_ABS})

# Normal Q-Q: sorted standardized residuals against theoretical normal quantiles
(theoretical_q, sample_q), (qq_slope, qq_intercept, _) = stats.probplot(df[STD_RESIDUALS].dropna())
qq_order = df[STD_RESIDUALS].dropna().sort_values().index
qq = pd.DataFrame({"Theoretical quantiles": theoretical_q, STD_RESIDUALS: sample_q}, index=qq_order)

# Number of model parameters, recovered from Cook's D = r² h / (p (1 - h))
r2h = df[STD_RESIDUALS] ** 2 * df[LEVERAGE]
n_params = int(round(np.nanmedian((r2h / (df[COOKS_D] * (1 - df[LEVERAGE])))[df[COOKS_D] > 1e-9])))

point_kws = {"color": IMPRINT_PALETTE[0], "alpha": 0.65, "s": 14, "edgecolors": PAGE_BG, "linewidths": 0.2, "zorder": 2}
scatter_kws = {**point_kws, "edgecolor": PAGE_BG, "linewidth": 0.2}
del scatter_kws["edgecolors"], scatter_kws["linewidths"]
smoother_kws = {"color": IMPRINT_PALETTE[1], "linewidth": 1.4, "zorder": 3}
label_kws = {"fontsize": 9, "color": INK_MUTED, "xytext": (3, 3), "textcoords": "offset points", "zorder": 5}

fig, axes = plt.subplots(2, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax1, ax2, ax3, ax4 = axes.ravel()

# Panel 1: residuals vs fitted with a LOWESS smoother and a zero line
sns.regplot(data=df, x=FITTED, y=RESIDUALS, ax=ax1, lowess=True, ci=None, scatter_kws=point_kws, line_kws=smoother_kws)
ax1.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.7)
ax1.set_title("Residuals vs Fitted")

# Panel 2: normal Q-Q with its reference line
sns.scatterplot(data=qq, x="Theoretical quantiles", y=STD_RESIDUALS, ax=ax2, **scatter_kws)
q_ends = np.array([qq["Theoretical quantiles"].min(), qq["Theoretical quantiles"].max()])
ax2.plot(q_ends, qq_slope * q_ends + qq_intercept, **smoother_kws)
ax2.set_title("Normal Q-Q")

# Panel 3: scale-location with a LOWESS smoother
sns.regplot(data=df, x=FITTED, y=SQRT_ABS, ax=ax3, lowess=True, ci=None, scatter_kws=point_kws, line_kws=smoother_kws)
ax3.set_title("Scale-Location")

# Panel 4: residuals vs leverage with mirrored Cook's distance contours
sns.scatterplot(data=df, x=LEVERAGE, y=STD_RESIDUALS, ax=ax4, **scatter_kws)
ax4.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.7)
y_bound = max(df[STD_RESIDUALS].abs().max() * 1.1, 4.0)
lev_range = np.linspace(max(df[LEVERAGE].min() * 0.5, 1e-4), min(df[LEVERAGE].max() * 1.3, 0.99), 400)
for level, linestyle in COOKS_LEVELS:
    contour = np.sqrt(level * n_params * (1 - lev_range) / lev_range)
    inside = contour <= y_bound
    ax4.plot(
        lev_range[inside],
        contour[inside],
        color=IMPRINT_PALETTE[3],
        linewidth=1.2,
        linestyle=linestyle,
        label=f"Cook's D = {level}",
    )
    ax4.plot(lev_range[inside], -contour[inside], color=IMPRINT_PALETTE[3], linewidth=1.2, linestyle=linestyle)
ax4.set_ylim(-y_bound, y_bound)
ax4.set_title("Residuals vs Leverage")
ax4.legend(fontsize=8, loc="lower center", ncol=2, framealpha=0.9)

# Label the most influential observations by index in every panel
for i in top_idx:
    ax1.annotate(str(i), (df.loc[i, FITTED], df.loc[i, RESIDUALS]), **label_kws)
    ax3.annotate(str(i), (df.loc[i, FITTED], df.loc[i, SQRT_ABS]), **label_kws)
    ax4.annotate(str(i), (df.loc[i, LEVERAGE], df.loc[i, STD_RESIDUALS]), **label_kws)
    ax2.annotate(str(i), (qq.loc[i, "Theoretical quantiles"], qq.loc[i, STD_RESIDUALS]), **label_kws)

# Style
for ax in (ax1, ax2, ax3, ax4):
    ax.set_xlabel(ax.get_xlabel(), fontsize=10)
    ax.set_ylabel(ax.get_ylabel(), fontsize=10)
    ax.set_title(ax.get_title(), fontsize=11, fontweight="medium")
    ax.tick_params(labelsize=8)
    ax.margins(y=0.12)
    sns.despine(ax=ax)
    ax.yaxis.grid(True, alpha=0.10, linewidth=0.5, color=INK)
ax4.set_ylim(-y_bound * 1.9, y_bound)  # the band below the contours holds the legend

fig.suptitle("diagnostic-regression-panel · python · seaborn · anyplot.ai", fontsize=13, fontweight="medium", color=INK)
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
