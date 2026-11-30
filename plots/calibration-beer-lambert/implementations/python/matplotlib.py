"""anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
STANDARDS_COLOR = IMPRINT_PALETTE[0]  # calibration standards and fit
UNKNOWN_COLOR = IMPRINT_PALETTE[1]  # unknown sample

# Constants
CONFIDENCE = 0.95  # coverage of the prediction interval
UNKNOWN_SHARE = 0.8  # the example unknown reads this share of the way up the measured absorbance range

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance

# Data: replace this block with your own table, for example df = pd.read_csv("standards.csv")
np.random.seed(42)
concentrations = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0])
absorbances = 0.045 * concentrations + np.random.normal(0, 0.008, len(concentrations))
absorbances[0] = 0.003
df = pd.DataFrame({CONCENTRATION: concentrations, ABSORBANCE: absorbances})

# Plot: reads only df and the constants above
std = df.dropna()
x_std = std[CONCENTRATION].to_numpy()
y_std = std[ABSORBANCE].to_numpy()
unknown_absorbance = round(y_std.min() + UNKNOWN_SHARE * (y_std.max() - y_std.min()), 2)

# Linear regression
slope, intercept, r_value, p_value, std_err = stats.linregress(x_std, y_std)
r_squared = r_value**2
unknown_concentration = (unknown_absorbance - intercept) / slope

# Axis range from the data: a little below the blank, room right of the last standard
x_span = x_std.max() - x_std.min()
x_lo = x_std.min() - 0.04 * x_span
x_hi = x_std.max() + 0.17 * x_span

# Regression line and prediction interval
conc_fit = np.linspace(x_lo, x_hi, 200)
abs_fit = slope * conc_fit + intercept

n = len(x_std)
dof = max(n - 2, 1)  # degrees of freedom of the fit, kept positive for a two-point table
residual_std = np.sqrt(np.sum((y_std - slope * x_std - intercept) ** 2) / dof)
se_pred = residual_std * np.sqrt(1 + 1 / n + (conc_fit - x_std.mean()) ** 2 / np.sum((x_std - x_std.mean()) ** 2))
t_crit = stats.t.ppf(0.5 + CONFIDENCE / 2, dof)
pred_upper = abs_fit + t_crit * se_pred
pred_lower = abs_fit - t_crit * se_pred

y_hi = max(pred_upper.max(), unknown_absorbance) * 1.03
y_lo = -0.03 * y_hi

# Canvas: 3200x1800 px landscape
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Prediction interval band
ax.fill_between(
    conc_fit,
    pred_lower,
    pred_upper,
    alpha=0.12,
    color=STANDARDS_COLOR,
    label=f"{CONFIDENCE:.0%} Prediction Interval",
    zorder=1,
)

# Fit line — PathEffects halo makes it pop above overlapping markers
(fit_line,) = ax.plot(conc_fit, abs_fit, color=STANDARDS_COLOR, linewidth=2.5, zorder=3, label="Linear Fit")
fit_line.set_path_effects([pe.withStroke(linewidth=5, foreground=PAGE_BG)])

# Calibration standards
ax.scatter(x_std, y_std, s=170, color=STANDARDS_COLOR, edgecolors=PAGE_BG, linewidth=1.0, zorder=5, label="Standards")

# Unknown sample dashed guide lines
ax.plot(
    [unknown_concentration, unknown_concentration],
    [y_lo, unknown_absorbance],
    linestyle="--",
    color=UNKNOWN_COLOR,
    linewidth=1.8,
    alpha=0.7,
    zorder=2,
)
ax.plot(
    [x_lo, unknown_concentration],
    [unknown_absorbance, unknown_absorbance],
    linestyle="--",
    color=UNKNOWN_COLOR,
    linewidth=1.8,
    alpha=0.7,
    zorder=2,
)

# Unknown sample marker
ax.scatter(
    [unknown_concentration],
    [unknown_absorbance],
    s=190,
    color=UNKNOWN_COLOR,
    edgecolors=PAGE_BG,
    linewidth=1.0,
    zorder=6,
    marker="D",
    label="Unknown Sample",
)

# Regression equation annotation — FancyBboxPatch background + two text elements
# for visual hierarchy: R² line rendered bold in brand green
ann_patch = FancyBboxPatch(
    (0.035, 0.775),
    0.265,
    0.175,
    boxstyle="round,pad=0.01",
    transform=ax.transAxes,
    facecolor=ELEVATED_BG,
    edgecolor=STANDARDS_COLOR,
    alpha=0.95,
    linewidth=1.0,
    zorder=7,
)
ax.add_patch(ann_patch)
ax.text(
    0.055,
    0.925,
    f"y = {slope:.4f}x + {intercept:.4f}",
    transform=ax.transAxes,
    fontsize=8,
    fontfamily="monospace",
    verticalalignment="top",
    color=INK,
    zorder=8,
)
ax.text(
    0.055,
    0.845,
    f"R² = {r_squared:.4f}",
    transform=ax.transAxes,
    fontsize=9,
    fontfamily="monospace",
    fontweight="bold",
    verticalalignment="top",
    color=STANDARDS_COLOR,
    zorder=8,
)

# Unknown annotation with arrow
ax.annotate(
    f"Unknown: {unknown_concentration:.1f} mg/L",
    xy=(unknown_concentration, unknown_absorbance),
    xytext=(unknown_concentration - 1.5, unknown_absorbance + 0.13),
    fontsize=8,
    fontweight="semibold",
    color=UNKNOWN_COLOR,
    arrowprops={"arrowstyle": "-|>", "color": UNKNOWN_COLOR, "lw": 1.5, "mutation_scale": 10},
    zorder=7,
)

# Axis value markers at the unknown's intercept points
ax.annotate(
    f"{unknown_concentration:.1f}",
    xy=(unknown_concentration, y_lo),
    xytext=(-6, 4),
    textcoords="offset points",
    fontsize=8,
    color=UNKNOWN_COLOR,
    fontweight="bold",
    ha="right",
    va="bottom",
)
ax.annotate(
    f"{unknown_absorbance:.2f}",
    xy=(x_lo, unknown_absorbance),
    xytext=(8, 3),
    textcoords="offset points",
    fontsize=8,
    color=UNKNOWN_COLOR,
    fontweight="bold",
    ha="left",
    va="bottom",
)

# Style
title = "calibration-beer-lambert · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", pad=10, color=INK)
ax.set_xlabel(CONCENTRATION, fontsize=10, labelpad=8, color=INK)
ax.set_ylabel(ABSORBANCE, fontsize=10, labelpad=8, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT, length=0)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
for spine in ["bottom", "left"]:
    ax.spines[spine].set_color(INK_SOFT)

# Custom absorbance formatter — two decimal places on y-axis ticks
ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f"))

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.xaxis.grid(True, alpha=0.08, linewidth=0.5, color=INK)
ax.set_xlim(x_lo, x_hi)
ax.set_ylim(y_lo, y_hi)

leg = ax.legend(fontsize=8, loc="lower right")
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
