"""anyplot.ai
scatter-regression-linear: Scatter Plot with Linear Regression
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Configure seaborn theme (see prompts/library/seaborn.md "Theme-adaptive Chrome")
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

# Columns: set these to your table's column names
STUDY_HOURS = "Study Hours per Week"  # role: x
EXAM_SCORE = "Exam Score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
# Weekly study hours vs exam score, with a realistic positive correlation.
np.random.seed(42)
n_points = 100
study_hours = np.random.uniform(2, 20, n_points)
exam_score = np.clip(38 + 2.9 * study_hours + np.random.normal(0, 8, n_points), 30, 100)
df = pd.DataFrame({STUDY_HOURS: study_hours, EXAM_SCORE: exam_score})

# Plot: reads only df and the constants above
# Regression statistics for the annotation (sns.regplot draws the fit + CI band itself)
slope, intercept, r_value, p_value, std_err = stats.linregress(df[STUDY_HOURS], df[EXAM_SCORE])
r_squared = r_value**2

# Canonical landscape canvas (see prompts/library/seaborn.md "Canvas")
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Idiomatic seaborn regression plot: scatter + linear fit + 95% CI band in one call
sns.regplot(
    data=df,
    x=STUDY_HOURS,
    y=EXAM_SCORE,
    ax=ax,
    ci=95,
    scatter_kws={"s": 60, "alpha": 0.6, "color": BRAND, "edgecolor": "white", "linewidths": 0.5},
    line_kws={"color": INK_SOFT, "linewidth": 2},
)
# regplot fills the CI band with the line color by default — recolor to brand green
# so it reads as "uncertainty around the data" rather than "uncertainty around the line".
ax.collections[-1].set_facecolor(BRAND)
ax.collections[-1].set_alpha(0.15)

# Marginal rug plot — seaborn-native touch that shows each variable's density along its axis
sns.rugplot(data=df, x=STUDY_HOURS, ax=ax, color=INK_SOFT, alpha=0.3, height=0.03)
sns.rugplot(data=df, y=EXAM_SCORE, ax=ax, color=INK_SOFT, alpha=0.2, height=0.02)

# Regression equation + R² annotation
equation_text = f"y = {slope:.2f}x + {intercept:.1f}\nR² = {r_squared:.3f}"
ax.annotate(
    equation_text,
    xy=(0.04, 0.95),
    xycoords="axes fraction",
    fontsize=9,
    verticalalignment="top",
    color=INK,
    bbox={"boxstyle": "round,pad=0.6", "facecolor": ELEVATED_BG, "alpha": 0.9, "edgecolor": INK_SOFT, "linewidth": 0.8},
)

# Labels and title
ax.set_xlabel(STUDY_HOURS, fontsize=10, color=INK)
ax.set_ylabel(EXAM_SCORE, fontsize=10, color=INK)
ax.set_title(
    "scatter-regression-linear · python · seaborn · anyplot.ai", fontsize=12, color=INK, fontweight="bold", pad=12
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Grid — both axes for scatter plots (see default-style-guide.md "Grid Guidelines")
ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.set_axisbelow(True)

# Spines — L-shaped frame
sns.despine(ax=ax)

# Axis limits with padding, derived from the data
score_min, score_max = df[EXAM_SCORE].min(), df[EXAM_SCORE].max()
score_span = score_max - score_min
ax.set_xlim(0, df[STUDY_HOURS].max() * 1.1131)
ax.set_ylim(score_min - 0.2155 * score_span, score_max + 0.081 * score_span)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
