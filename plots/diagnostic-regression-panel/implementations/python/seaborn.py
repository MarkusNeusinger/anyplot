""" anyplot.ai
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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
POINT_COLOR = IMPRINT_PALETTE[0]
SMOOTHER_COLOR = IMPRINT_PALETTE[1]
CONTOUR_COLOR = IMPRINT_PALETTE[3]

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
    },
)

# Constants
COOKS_CONTOURS = {0.5: "--", 1.0: "-"}  # Cook's distance levels of R's plot(lm) and their line styles
N_LABELLED = 3  # the most influential observations get their index written beside them

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESIDUALS = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table, for example df = pd.read_csv("diagnostics.csv")
# An OLS fit of 150 observations on three predictors, with two vertical outliers
# (rows 42 and 99) and one high-leverage point (row 130)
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
        FITTED: model.fittedvalues,
        RESIDUALS: model.resid,
        STD_RESIDUALS: influence.resid_studentized_internal,
        LEVERAGE: influence.hat_matrix_diag,
        COOKS_D: influence.cooks_distance[0],
    }
)

# Plot: reads only df and the constants above
# The trace of the hat matrix is the number of model parameters, which the Cook's contours need
n_params = df[LEVERAGE].sum()
influential = df[COOKS_D].nlargest(N_LABELLED).index
scale_location = np.sqrt(df[STD_RESIDUALS].abs())
qq_sample = df[STD_RESIDUALS].dropna().sort_values()
(qq_theoretical, _), (qq_slope, qq_intercept, _) = stats.probplot(qq_sample.to_numpy())
qq_theoretical = pd.Series(qq_theoretical, index=qq_sample.index)

scatter_kws = {"s": 18, "alpha": 0.75, "edgecolors": PAGE_BG, "linewidths": 0.3, "zorder": 2}
line_kws = {"color": SMOOTHER_COLOR, "linewidth": 1.5, "zorder": 3}

fig, axes = plt.subplots(2, 2, figsize=(6, 6), dpi=400)
ax_fit, ax_qq, ax_scale, ax_lev = axes.flat

# Residuals vs Fitted, with a LOWESS smoother and the zero line
sns.regplot(
    data=df,
    x=FITTED,
    y=RESIDUALS,
    lowess=True,
    ci=None,
    color=POINT_COLOR,
    scatter_kws=scatter_kws,
    line_kws=line_kws,
    ax=ax_fit,
)
ax_fit.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", zorder=1)

# Normal Q-Q of the standardized residuals, with the reference line through the quantiles
sns.scatterplot(x=qq_theoretical, y=qq_sample, color=POINT_COLOR, ax=ax_qq, **scatter_kws)
ax_qq.axline((0, qq_intercept), slope=qq_slope, **line_kws)

# Scale-Location, with a LOWESS smoother
sns.regplot(
    x=df[FITTED],
    y=scale_location,
    lowess=True,
    ci=None,
    color=POINT_COLOR,
    scatter_kws=scatter_kws,
    line_kws=line_kws,
    ax=ax_scale,
)

# Residuals vs Leverage, with Cook's distance contours mirrored around zero
sns.scatterplot(data=df, x=LEVERAGE, y=STD_RESIDUALS, color=POINT_COLOR, ax=ax_lev, **scatter_kws)
ax_lev.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle="--", zorder=1)
y_bound = df[STD_RESIDUALS].abs().max() * 1.15
lev_grid, res_grid = np.meshgrid(
    np.linspace(df[LEVERAGE].min() * 0.5, min(df[LEVERAGE].max() * 1.15, 0.99), 300),
    np.linspace(-y_bound, y_bound, 300),
)
cooks_field = res_grid**2 * lev_grid / (n_params * (1 - lev_grid))
contours = ax_lev.contour(
    lev_grid,
    res_grid,
    cooks_field,
    levels=list(COOKS_CONTOURS),
    colors=CONTOUR_COLOR,
    linestyles=list(COOKS_CONTOURS.values()),
    linewidths=1.1,
    zorder=1,
)
# Each level is written once, inline in a gap of its upper contour toward the right edge, where the
# curves run apart and no observations crowd; the inner contour has the room to name the measure.
# A level whose contour stays outside the panel gets no label.
drawn = {
    level: any(len(segment) for segment in segments)
    for level, segments in zip(contours.levels, contours.allsegs, strict=True)
}
for rank, level in enumerate(COOKS_CONTOURS):
    label_lev = lev_grid.min() + (0.75 + 0.1 * rank) * np.ptp(lev_grid)
    label_res = min(np.sqrt(level * n_params * (1 - label_lev) / label_lev), 0.9 * y_bound)
    name = "Cook's D" if rank == 0 else "D"
    if drawn.get(level) and np.isfinite(label_res):
        ax_lev.clabel(
            contours,
            levels=[level],
            manual=[(label_lev, label_res)],
            fmt={level: f"{name} = {level:g}"},
            fontsize=8,
            colors=INK_SOFT,
            inline_spacing=3,
        )


# Each influential observation's index sits beside its point, on the side that faces the panel's centre
def label_influential(ax, x, y):
    centre = np.mean(ax.get_xlim())
    for obs in influential:
        if obs in x.index and pd.notna(x[obs]) and pd.notna(y[obs]):
            left = x[obs] > centre
            ax.annotate(
                str(obs),
                (x[obs], y[obs]),
                xytext=(-5 if left else 5, 0),
                textcoords="offset points",
                ha="right" if left else "left",
                va="center",
                fontsize=8,
                color=INK_SOFT,
            )


label_influential(ax_fit, df[FITTED], df[RESIDUALS])
label_influential(ax_qq, qq_theoretical, qq_sample)
label_influential(ax_scale, df[FITTED], scale_location)
label_influential(ax_lev, df[LEVERAGE], df[STD_RESIDUALS])

# Style: the same chrome on all four panels
panels = [
    (ax_fit, "Residuals vs Fitted", FITTED, RESIDUALS),
    (ax_qq, "Normal Q-Q", "Theoretical quantiles", STD_RESIDUALS),
    (ax_scale, "Scale-Location", FITTED, f"√|{STD_RESIDUALS}|"),
    (ax_lev, "Residuals vs Leverage", LEVERAGE, STD_RESIDUALS),
]
for ax, title, xlabel, ylabel in panels:
    ax.set_title(title, fontsize=11, fontweight="medium", color=INK)
    ax.set_xlabel(xlabel, fontsize=10, color=INK)
    ax.set_ylabel(ylabel, fontsize=10, color=INK)
    ax.tick_params(labelsize=8, colors=INK_SOFT)
    ax.yaxis.grid(True, linewidth=0.5)
    sns.despine(ax=ax)

fig.suptitle("diagnostic-regression-panel · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
