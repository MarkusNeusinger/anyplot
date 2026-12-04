"""anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESIDUALS = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table of regression diagnostics, one row per observation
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
        STD_RESIDUALS: influence.resid_studentized_internal,
        LEVERAGE: influence.hat_matrix_diag,
        COOKS_D: influence.cooks_distance[0],
    }
)

# Plot — 2x2 diagnostic grid, square canvas since the layout is grid-based/symmetric
fitted = df[FITTED].to_numpy()
resid = df[RESIDUALS].to_numpy()
std_resid = df[STD_RESIDUALS].to_numpy()
leverage = df[LEVERAGE].to_numpy()
n_params = round(np.nansum(leverage))  # the hat matrix trace equals the number of fitted parameters
top_influential = np.argsort(df[COOKS_D].to_numpy())[-3:][::-1]

fig, axes = plt.subplots(2, 2, figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
for panel in axes.flat:
    panel.set_facecolor(PAGE_BG)

point_kw = {"s": 65, "color": BRAND, "alpha": 0.6, "edgecolors": PAGE_BG, "linewidth": 0.4}
highlight_kw = {"s": 130, "facecolors": "none", "edgecolors": INK, "linewidth": 1.3, "zorder": 5}
label_kw = {"fontsize": 7, "color": INK_SOFT, "textcoords": "offset points"}
# Offsets in points per influential point, chosen per panel so each label sits in clear
# space beside its own ring (same order as top_influential).
offsets_resid = [(6, 6), (-4, 11), (-15, 5)]
offsets_scale = [(6, 6), (7, -12), (-15, 5)]
offsets_qq = [(6, 6), (-3, 10), (-15, 5)]
offsets_leverage = [(6, 6), (7, -12), (-15, 5)]

# Subplot 1: Residuals vs Fitted
ax = axes[0, 0]
ax.scatter(fitted, resid, **point_kw)
ax.scatter(fitted[top_influential], resid[top_influential], **highlight_kw)
ax.axhline(0, color=INK_SOFT, linewidth=1.0, linestyle="--")
lowess_rf = sm.nonparametric.lowess(resid, fitted, frac=0.6)
ax.plot(lowess_rf[:, 0], lowess_rf[:, 1], color=LOWESS_COLOR, linewidth=2.0)
for i, idx in enumerate(top_influential):
    ax.annotate(str(idx), (fitted[idx], resid[idx]), xytext=offsets_resid[i], **label_kw)
ax.set_title("Residuals vs Fitted", fontsize=11, color=INK)
ax.set_xlabel(FITTED, fontsize=9, color=INK)
ax.set_ylabel(RESIDUALS, fontsize=9, color=INK)

# Subplot 2: Normal Q-Q
ax = axes[0, 1]
osm, osr = stats.probplot(std_resid, dist="norm", fit=False)
ax.scatter(osm, osr, **point_kw)
qq_bound = (min(osm.min(), osr.min()), max(osm.max(), osr.max()))
ax.plot(qq_bound, qq_bound, color=INK_SOFT, linewidth=1.0, linestyle="--")
rank_of = {obs: rank for rank, obs in enumerate(np.argsort(std_resid))}
qq_x = np.array([osm[rank_of[idx]] for idx in top_influential])
qq_y = np.array([osr[rank_of[idx]] for idx in top_influential])
ax.scatter(qq_x, qq_y, **highlight_kw)
for i, idx in enumerate(top_influential):
    ax.annotate(str(idx), (qq_x[i], qq_y[i]), xytext=offsets_qq[i], **label_kw)
ax.set_title("Normal Q-Q", fontsize=11, color=INK)
ax.set_xlabel("Theoretical quantiles", fontsize=9, color=INK)
ax.set_ylabel(STD_RESIDUALS, fontsize=9, color=INK)

# Subplot 3: Scale-Location
ax = axes[1, 0]
sqrt_std_resid = np.sqrt(np.abs(std_resid))
ax.scatter(fitted, sqrt_std_resid, **point_kw)
ax.scatter(fitted[top_influential], sqrt_std_resid[top_influential], **highlight_kw)
lowess_sl = sm.nonparametric.lowess(sqrt_std_resid, fitted, frac=0.6)
ax.plot(lowess_sl[:, 0], lowess_sl[:, 1], color=LOWESS_COLOR, linewidth=2.0)
for i, idx in enumerate(top_influential):
    ax.annotate(str(idx), (fitted[idx], sqrt_std_resid[idx]), xytext=offsets_scale[i], **label_kw)
ax.set_title("Scale-Location", fontsize=11, color=INK)
ax.set_xlabel(FITTED, fontsize=9, color=INK)
ax.set_ylabel(f"√|{STD_RESIDUALS}|", fontsize=9, color=INK)

# Subplot 4: Residuals vs Leverage with Cook's distance contours
ax = axes[1, 1]
ax.scatter(leverage, std_resid, **point_kw)
ax.scatter(leverage[top_influential], std_resid[top_influential], **highlight_kw)
ax.axhline(0, color=INK_SOFT, linewidth=0.8, linestyle=":")
# x-range reaches past the data so both contours enter the panel; the y-range is the
# larger of the data and the D=1 contour at the right edge, so they clip at the axis edge
x_high = np.nanmax(leverage) * 1.6
y_edge = np.sqrt(1.0 * n_params * max(1 - x_high, 0) / x_high) * 1.05
y_limit = max(y_edge, np.nanmax(np.abs(std_resid)) * 1.15)
h_grid = np.linspace(max(np.nanmin(leverage), 1e-3), x_high, 300)
for cooks_level, style in ((0.5, "--"), (1.0, "-")):
    bound = np.sqrt(cooks_level * n_params * np.clip(1 - h_grid, 0, None) / h_grid)
    ax.plot(h_grid, bound, color=AMBER, linewidth=1.2, linestyle=style)
    ax.plot(h_grid, -bound, color=AMBER, linewidth=1.2, linestyle=style)
    # Label the upper contour (text below its line) at its rightmost point inside the y-range
    inside = np.flatnonzero(bound <= y_limit * 0.96)
    label_at = inside[-1] if inside.size else len(h_grid) - 1
    ax.annotate(
        f"D={cooks_level:g}",
        (h_grid[label_at], bound[label_at]),
        xytext=(-3, -4),
        textcoords="offset points",
        ha="right",
        va="top",
        fontsize=8,
        fontweight="bold",
        color=INK_SOFT,
    )
for i, idx in enumerate(top_influential):
    ax.annotate(str(idx), (leverage[idx], std_resid[idx]), xytext=offsets_leverage[i], **label_kw)
ax.set_xlim(0, x_high)
ax.set_ylim(-y_limit, y_limit)
ax.set_title("Residuals vs Leverage", fontsize=11, color=INK)
ax.set_xlabel(LEVERAGE, fontsize=9, color=INK)
ax.set_ylabel(STD_RESIDUALS, fontsize=9, color=INK)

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
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK)

# Save
fig.tight_layout()  # also reserves room for the suptitle
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default
