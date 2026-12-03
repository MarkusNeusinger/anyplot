"""anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Created: 2026-08-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — position 1 is always brand green
BRAND = "#009E73"
LOWESS_COLOR = "#C475FD"  # Imprint palette position 2
AMBER = "#DDCC77"  # semantic anchor — Cook's distance warning contours

# Constants
TOP_N = 3  # number of most influential observations (highest Cook's distance) that get labeled

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESID = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table of model diagnostics, for example df = pd.read_csv("diagnostics.csv")
# Here: an OLS dose-response model on heteroscedastic, mildly non-linear data
np.random.seed(42)
n = 120
dose_mg = np.random.uniform(5, 95, n)
noise_scale = 1.0 + 0.035 * dose_mg
response = 22 + 1.65 * dose_mg + 0.012 * dose_mg**2 + np.random.normal(0, 5, n) * noise_scale

# A few deliberately influential observations (high leverage / high residual)
response[3] += 55
response[15] += 48
dose_mg[7] = 98

model = sm.OLS(response, sm.add_constant(dose_mg)).fit()
influence = model.get_influence()
df = pd.DataFrame(
    {
        FITTED: model.fittedvalues,
        RESIDUALS: model.resid,
        STD_RESID: influence.resid_studentized_internal,
        LEVERAGE: influence.hat_matrix_diag,
        COOKS_D: influence.cooks_distance[0],
    }
)

# Plot: reads only df and the constants above
n_params = round(df[LEVERAGE].sum())  # the hat matrix trace equals the number of model parameters
top_influential = df.nlargest(TOP_N, COOKS_D).index.to_numpy()
sqrt_std_resid = np.sqrt(df[STD_RESID].abs())


def label_points(ax, xs, ys):
    """Index-label the influential points, each pushed toward the inside of the panel."""
    x_lo, x_hi = ax.get_xlim()
    y_lo, y_hi = ax.get_ylim()
    for idx, x, y in zip(top_influential, xs, ys, strict=True):
        right = x < (x_lo + x_hi) / 2
        up = y < (y_lo + y_hi) / 2
        ax.annotate(
            str(idx),
            (x, y),
            xytext=(7 if right else -7, 7 if up else -7),
            ha="left" if right else "right",
            va="bottom" if up else "top",
            **label_kw,
        )


# 2x2 diagnostic grid, square canvas since the layout is grid-based/symmetric
fig, axes = plt.subplots(2, 2, figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
for panel in axes.flat:
    panel.set_facecolor(PAGE_BG)

point_kw = {"s": 65, "color": BRAND, "alpha": 0.6, "edgecolors": PAGE_BG, "linewidth": 0.4}
highlight_kw = {"s": 130, "facecolors": "none", "edgecolors": INK, "linewidth": 1.3, "zorder": 5}
label_kw = {"fontsize": 7, "color": INK_SOFT, "textcoords": "offset points"}

# Subplot 1: Residuals vs Fitted
ax = axes[0, 0]
ax.scatter(df[FITTED], df[RESIDUALS], **point_kw)
ax.scatter(df.loc[top_influential, FITTED], df.loc[top_influential, RESIDUALS], **highlight_kw)
ax.axhline(0, color=INK_SOFT, linewidth=1.0, linestyle="--")
lowess_rf = sm.nonparametric.lowess(df[RESIDUALS], df[FITTED], frac=0.6)
ax.plot(lowess_rf[:, 0], lowess_rf[:, 1], color=LOWESS_COLOR, linewidth=2.0)
label_points(ax, df.loc[top_influential, FITTED], df.loc[top_influential, RESIDUALS])
ax.set_title("Residuals vs Fitted", fontsize=11, color=INK)
ax.set_xlabel(FITTED, fontsize=9, color=INK)
ax.set_ylabel(RESIDUALS, fontsize=9, color=INK)

# Subplot 2: Normal Q-Q
ax = axes[0, 1]
osm, osr = stats.probplot(df[STD_RESID], dist="norm", fit=False)
ax.scatter(osm, osr, **point_kw)
qq_bound = (min(osm.min(), osr.min()), max(osm.max(), osr.max()))
ax.plot(qq_bound, qq_bound, color=INK_SOFT, linewidth=1.0, linestyle="--")
rank_of = {obs: rank for rank, obs in enumerate(np.argsort(df[STD_RESID].to_numpy()))}
qq_x = [osm[rank_of[idx]] for idx in top_influential]
qq_y = [osr[rank_of[idx]] for idx in top_influential]
ax.scatter(qq_x, qq_y, **highlight_kw)
label_points(ax, qq_x, qq_y)
ax.set_title("Normal Q-Q", fontsize=11, color=INK)
ax.set_xlabel("Theoretical quantiles", fontsize=9, color=INK)
ax.set_ylabel(STD_RESID, fontsize=9, color=INK)

# Subplot 3: Scale-Location
ax = axes[1, 0]
ax.scatter(df[FITTED], sqrt_std_resid, **point_kw)
ax.scatter(df.loc[top_influential, FITTED], sqrt_std_resid[top_influential], **highlight_kw)
lowess_sl = sm.nonparametric.lowess(sqrt_std_resid, df[FITTED], frac=0.6)
ax.plot(lowess_sl[:, 0], lowess_sl[:, 1], color=LOWESS_COLOR, linewidth=2.0)
label_points(ax, df.loc[top_influential, FITTED], sqrt_std_resid[top_influential])
ax.set_title("Scale-Location", fontsize=11, color=INK)
ax.set_xlabel(FITTED, fontsize=9, color=INK)
ax.set_ylabel(f"√|{STD_RESID}|", fontsize=9, color=INK)

# Subplot 4: Residuals vs Leverage with Cook's distance contours
ax = axes[1, 1]
ax.scatter(df[LEVERAGE], df[STD_RESID], **point_kw)
ax.scatter(df.loc[top_influential, LEVERAGE], df.loc[top_influential, STD_RESID], **highlight_kw)
ax.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle=":")
h_grid = np.linspace(max(df[LEVERAGE].min(), 1e-3), df[LEVERAGE].max() * 1.05, 200)
for cooks_level, style in ((0.5, "--"), (1.0, "-")):
    bound = np.sqrt(cooks_level * n_params * (1 - h_grid) / h_grid)
    ax.plot(h_grid, bound, color=AMBER, linewidth=1.2, linestyle=style)
    ax.plot(h_grid, -bound, color=AMBER, linewidth=1.2, linestyle=style)
    ax.text(h_grid[-1], bound[-1], f"D={cooks_level:g}", fontsize=7, color=AMBER, va="bottom")
label_points(ax, df.loc[top_influential, LEVERAGE], df.loc[top_influential, STD_RESID])
ax.set_title("Residuals vs Leverage", fontsize=11, color=INK)
ax.set_xlabel(LEVERAGE, fontsize=9, color=INK)
ax.set_ylabel(STD_RESID, fontsize=9, color=INK)

# Shared chrome across all four subplots
for panel in axes.flat:
    panel.tick_params(axis="both", labelsize=8, colors=INK_MUTED, labelcolor=INK_MUTED)
    panel.spines["top"].set_visible(False)
    panel.spines["right"].set_visible(False)
    for side in ("left", "bottom"):
        panel.spines[side].set_color(INK_SOFT)
    panel.yaxis.grid(True, alpha=0.15, linewidth=0.7, color=INK)

title = "diagnostic-regression-panel · python · matplotlib · anyplot.ai"
title_fontsize = 12 if len(title) <= 67 else max(8, round(12 * 67 / len(title)))
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.995)

# Save
fig.tight_layout(rect=(0, 0, 1, 0.97))
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default
