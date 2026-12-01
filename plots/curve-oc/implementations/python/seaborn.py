"""anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import binom


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution anchor for risk markers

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
sns.set_context("notebook", font_scale=1.0)

# Constants
AQL = 0.02  # acceptable quality level, producer's risk is measured here
LTPD = 0.10  # lot tolerance percent defective, consumer's risk is measured here

# Columns: set these to your table's column names
FRACTION = "Fraction Defective (p)"  # role: fraction_defective
ACCEPT = "Probability of Acceptance P(a)"  # role: probability_acceptance
PLAN = "Sampling Plan"  # role: sample_plan
SAMPLE_SIZE = "Sample size n"  # role: extra
ACCEPT_NUMBER = "Acceptance number c"  # role: extra

# Data: replace this block with your own table of simulated lot inspections (one row per lot, 0 = reject, 1 = accept)
np.random.seed(42)
N_SIMS = 5000  # runs per (plan, defect-level): large N gives smooth curves and tight CI bands
x_grid = np.linspace(0, 0.20, 50)
sample_plans = [(50, 1), (80, 2), (100, 2)]

sim_dfs = []
for n, c in sample_plans:
    outcomes = np.random.binomial(n, x_grid[:, None], (len(x_grid), N_SIMS))
    sim_dfs.append(
        pd.DataFrame(
            {
                FRACTION: np.repeat(x_grid, N_SIMS),
                ACCEPT: (outcomes <= c).astype(float).ravel(),
                PLAN: f"n={n}, c={c}",
                SAMPLE_SIZE: n,
                ACCEPT_NUMBER: c,
            }
        )
    )
df = pd.concat(sim_dfs, ignore_index=True)

# Plot
plans = df.drop_duplicates(PLAN)
focus = plans.iloc[len(plans) // 2]  # the middle plan carries the risk markers
prob_at_aql = binom.cdf(focus[ACCEPT_NUMBER], focus[SAMPLE_SIZE], AQL)
beta_risk = binom.cdf(focus[ACCEPT_NUMBER], focus[SAMPLE_SIZE], LTPD)
alpha_risk = 1 - prob_at_aql
x_min, x_max = df[FRACTION].min(), df[FRACTION].max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# seaborn aggregates empirical runs and adds 95% CI shading — distinctive statistical feature
sns.lineplot(
    data=df,
    x=FRACTION,
    y=ACCEPT,
    hue=PLAN,
    palette=IMPRINT_PALETTE[: len(plans)],
    linewidth=2.5,
    errorbar=("se", 1.96),
    ax=ax,
)

# AQL and LTPD reference lines
ax.axvline(x=AQL, color=INK_SOFT, linestyle="--", linewidth=1.0, alpha=0.6)
ax.axvline(x=LTPD, color=INK_SOFT, linestyle="--", linewidth=1.0, alpha=0.6)
label_tf = ax.get_xaxis_transform()  # x in data units, y in axes fraction
ax.text(AQL + 0.002, 0.94, f"AQL = {AQL}", fontsize=8, color=INK_MUTED, va="bottom", transform=label_tf)
ax.text(LTPD + 0.002, 0.94, f"LTPD = {LTPD}", fontsize=8, color=INK_MUTED, va="bottom", transform=label_tf)

# Risk markers using amber (warning/caution anchor) at theoretical values
ax.plot(AQL, prob_at_aql, "o", color=ANYPLOT_AMBER, markersize=6, zorder=5)
ax.plot(LTPD, beta_risk, "o", color=ANYPLOT_AMBER, markersize=6, zorder=5)

# Annotation with filled background so text stands out against reference line dashes
bbox_style = {"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": INK_MUTED, "alpha": 0.9}
ax.annotate(
    f"Producer's risk\nα = {alpha_risk:.3f}",
    xy=(AQL, prob_at_aql),
    xytext=(AQL + 0.020, prob_at_aql - 0.10),
    fontsize=8,
    color=INK_SOFT,
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.0},
    bbox=bbox_style,
)

ax.annotate(
    f"Consumer's risk\nβ = {beta_risk:.3f}",
    xy=(LTPD, beta_risk),
    xytext=(LTPD + 0.020, beta_risk + 0.13),
    fontsize=8,
    color=INK_SOFT,
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.0},
    bbox=bbox_style,
)

# Style
ax.set_title("curve-oc · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(FRACTION, fontsize=10, color=INK)
ax.set_ylabel(ACCEPT, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_xlim(x_min, x_max)
ax.set_ylim(0, 1.10)

# Legend
legend = ax.get_legend()
legend.set_title(PLAN)
plt.setp(legend.get_title(), fontsize=8, fontweight="medium", color=INK)
plt.setp(legend.get_texts(), fontsize=8, color=INK_SOFT)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_frame().set_linewidth(0.5)

plt.tight_layout()

# Save — no bbox_inches='tight' to preserve exact 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
