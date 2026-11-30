"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Seaborn theme with theme-adaptive chrome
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
        "grid.color": INK_SOFT,
        "grid.alpha": 0.2,
        "grid.linewidth": 0.6,
        "axes.grid": False,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
        "font.family": "sans-serif",
    },
)
sns.set_context("notebook", font_scale=1.0)

# Constants
PSEUDO_CI_Z = 1.96  # pseudo 95% confidence limits: summary effect ± 1.96 * SE
PRECISION_CUTS = [0.15, 0.30]  # standard errors separating the precision tiers
PRECISION_TIERS = ["High precision", "Moderate precision", "Low precision"]

# Columns: set these to your table's column names
EFFECT_SIZE = "Log odds ratio (drug vs placebo)"  # role: effect_size
STD_ERROR = "Standard error"  # role: std_error
STUDY = "Study"  # role: study
WEIGHT = "Inverse-variance weight"  # role: extra
PRECISION = "Precision tier"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("trials.csv")
np.random.seed(42)
true_effect = -0.35
study_names = [
    "Adams 2018",
    "Baker 2019",
    "Chen 2017",
    "Diaz 2020",
    "Evans 2016",
    "Fischer 2021",
    "Garcia 2019",
    "Hughes 2018",
    "Ibrahim 2020",
    "Jones 2017",
    "Kim 2021",
    "Lee 2019",
    "Martinez 2020",
    "Novak 2018",
    "O'Brien 2022",
]
n_studies = len(study_names)
std_errors = np.concatenate(
    [np.random.uniform(0.05, 0.15, 5), np.random.uniform(0.15, 0.30, 6), np.random.uniform(0.30, 0.50, 4)]
)
effect_sizes = true_effect + np.random.normal(0, 1, n_studies) * std_errors
effect_sizes[-2] += 0.25
effect_sizes[-1] += 0.30
df = pd.DataFrame({STUDY: study_names, EFFECT_SIZE: effect_sizes, STD_ERROR: std_errors})

# Plot
df[WEIGHT] = 1 / df[STD_ERROR] ** 2
df[PRECISION] = pd.cut(df[STD_ERROR], bins=[0, *PRECISION_CUTS, np.inf], labels=PRECISION_TIERS)
observed = df[[EFFECT_SIZE, WEIGHT]].dropna()
summary_effect = np.average(observed[EFFECT_SIZE], weights=observed[WEIGHT])
tier_palette = dict(zip(PRECISION_TIERS, IMPRINT_PALETTE, strict=False))

# Landscape 3200×1800 px (figsize=(8, 4.5), dpi=400, no bbox_inches='tight')
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

se_range = np.linspace(0, df[STD_ERROR].max() * 1.1, 300)
ci_left = summary_effect - PSEUDO_CI_Z * se_range
ci_right = summary_effect + PSEUDO_CI_Z * se_range

# Pseudo 95% CI funnel region
ax.fill_betweenx(se_range, ci_left, ci_right, color=INK_MUTED, alpha=0.10)
ax.plot(ci_left, se_range, color=INK_SOFT, linewidth=1.2, linestyle="--", alpha=0.5)
ax.plot(ci_right, se_range, color=INK_SOFT, linewidth=1.2, linestyle="--", alpha=0.5)

# Reference lines: summary effect (structural INK neutral) and null effect
ax.axvline(x=summary_effect, color=INK, linewidth=2.0, alpha=0.85, zorder=4)
ax.axvline(x=0, color=INK_SOFT, linewidth=1.2, linestyle=":", alpha=0.5, zorder=3)

# Studies by precision tier; marker area grows with study weight
sns.scatterplot(
    data=df,
    x=EFFECT_SIZE,
    y=STD_ERROR,
    hue=PRECISION,
    size=WEIGHT,
    sizes=(120, 360),
    palette=tier_palette,
    edgecolor="white",
    linewidth=0.8,
    alpha=0.85,
    zorder=5,
    ax=ax,
    legend=False,
)

# Seaborn rugplot for the marginal effect size distribution
sns.rugplot(data=df, x=EFFECT_SIZE, height=0.04, color=INK_SOFT, alpha=0.65, ax=ax)

# Label the two least precise studies; the rightmost one is labelled to its left to stay on the canvas
outliers = df.nlargest(2, STD_ERROR)
rightmost = outliers[EFFECT_SIZE].max()
for _, row in outliers.iterrows():
    x_offset = -75 if row[EFFECT_SIZE] == rightmost else 10
    ax.annotate(
        row[STUDY],
        xy=(row[EFFECT_SIZE], row[STD_ERROR]),
        xytext=(x_offset, -3),
        textcoords="offset points",
        fontsize=8,
        fontstyle="italic",
        color=INK_MUTED,
    )

# Axis style
ax.invert_yaxis()
ax.set_xlabel(EFFECT_SIZE, fontsize=10)
ax.set_ylabel(STD_ERROR, fontsize=10)
ax.set_title(
    "funnel-meta-analysis · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=10, color=INK
)
ax.tick_params(axis="both", labelsize=8)

# X-axis: cover the full funnel extent at the largest SE plus the data range
funnel_half_width = PSEUDO_CI_Z * se_range[-1]
x_min = min(summary_effect - funnel_half_width, df[EFFECT_SIZE].min()) - 0.08
x_max = max(summary_effect + funnel_half_width, df[EFFECT_SIZE].max()) + 0.08
ax.set_xlim(x_min, x_max)

sns.despine(ax=ax)

# Y-axis-only grid (style guide preference)
ax.yaxis.grid(True, alpha=0.2, linewidth=0.8, color=INK_SOFT)
ax.xaxis.grid(False)

# Legend
legend_elements = [
    Line2D([0], [0], color=INK, linewidth=2.0, alpha=0.85, label=f"Summary effect ({summary_effect:.2f})"),
    Line2D([0], [0], color=INK_SOFT, linewidth=1.2, linestyle=":", alpha=0.5, label="Null effect (0)"),
]
for i, tier in enumerate(PRECISION_TIERS):
    legend_elements.append(
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="None",
            markeredgecolor="none",
            markerfacecolor=IMPRINT_PALETTE[i],
            markersize=7 - i,
            label=tier,
        )
    )
ax.legend(handles=legend_elements, fontsize=8, frameon=False, loc="lower left")

# Size encoding note and summary-effect label at the funnel apex
ax.text(
    0.98,
    0.03,
    "Circle size ∝ study weight",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=8,
    color=INK_MUTED,
    fontstyle="italic",
)
ax.annotate(
    f"WM = {summary_effect:.2f}",
    xy=(summary_effect, 0),
    xytext=(30, 12),
    textcoords="offset points",
    fontsize=8,
    color=INK_SOFT,
    arrowprops={"arrowstyle": "-", "color": INK_MUTED, "lw": 0.7},
)

# Save — figsize × dpi produces the exact 3200×1800 target
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
