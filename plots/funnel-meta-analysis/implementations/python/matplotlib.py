""" anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — position 1 (inside funnel) and position 5 semantic anchor (outside = bias)
BRAND = "#009E73"  # Imprint palette position 1
RED = "#AE3030"  # Imprint palette position 5 — semantic anchor for bad/error

# Columns: set these to your table's column names
EFFECT = "Log Odds Ratio"  # role: effect_size
SE = "Standard Error"  # role: std_error

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
# 15 RCTs comparing drug vs placebo (log odds ratios)
np.random.seed(42)
true_effect = -0.4

std_errors = np.concatenate(
    [np.random.uniform(0.05, 0.15, 4), np.random.uniform(0.15, 0.30, 5), np.random.uniform(0.30, 0.55, 6)]
)
effect_sizes = true_effect + np.random.normal(0, std_errors)

# Introduce mild asymmetry (publication bias): shift small studies toward significance
small_study_mask = std_errors > 0.35
effect_sizes[small_study_mask] -= np.random.uniform(0.05, 0.20, small_study_mask.sum())

df = pd.DataFrame({EFFECT: effect_sizes, SE: std_errors})

# Plot: reads only df and the constants above
effect = df[EFFECT].to_numpy()
se = df[SE].to_numpy()
weights = 1 / se**2
valid = np.isfinite(effect) & np.isfinite(weights)
summary_effect = np.average(effect[valid], weights=weights[valid])

# Funnel boundaries: pseudo 95% limits, from the apex (SE=0) to just above the largest SE
se_bottom = np.nanmax(se) * 1.18
se_range = np.linspace(0, se_bottom * 0.92, 200)
upper_ci = summary_effect + 1.96 * se_range
lower_ci = summary_effect - 1.96 * se_range

# Classify studies: inside or outside the pseudo 95% CI funnel
inside_funnel = np.abs(effect - summary_effect) <= 1.96 * se

# Weight-proportional marker sizing, the meta-analysis convention (larger = more precise)
w_min, w_max = np.nanmin(weights), np.nanmax(weights)
marker_sizes = 80 + (weights - w_min) / (w_max - w_min) * 440

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Funnel region
ax.fill_betweenx(se_range, lower_ci, upper_ci, color=BRAND, alpha=0.06)
ax.plot(upper_ci, se_range, color=BRAND, linewidth=1.8, alpha=0.5, linestyle="--")
ax.plot(lower_ci, se_range, color=BRAND, linewidth=1.8, alpha=0.5, linestyle="--")

# Reference lines
summary_line = ax.axvline(x=summary_effect, color=INK, linewidth=2.0, alpha=0.85, label="Summary effect")
summary_line.set_path_effects([pe.Stroke(linewidth=3.5, foreground=PAGE_BG, alpha=0.5), pe.Normal()])
ax.axvline(x=0, color=INK_SOFT, linewidth=1.5, linestyle=":", alpha=0.6, label="Null effect (OR=1)")

# Studies — color by funnel position, sized by inverse-variance weight
ax.scatter(
    effect[inside_funnel],
    se[inside_funnel],
    s=marker_sizes[inside_funnel],
    color=BRAND,
    edgecolors=PAGE_BG,
    linewidth=0.8,
    zorder=5,
    alpha=0.85,
    label="Inside funnel",
)
ax.scatter(
    effect[~inside_funnel],
    se[~inside_funnel],
    s=marker_sizes[~inside_funnel],
    color=RED,
    edgecolors=PAGE_BG,
    linewidth=0.8,
    zorder=5,
    alpha=0.85,
    marker="D",
    label="Outside funnel",
)

# Annotate the most prominent outlier suggesting publication bias
if (~inside_funnel).any():
    outlier_idx = np.where(~inside_funnel)[0]
    left_outliers = outlier_idx[effect[outlier_idx] < summary_effect]
    if len(left_outliers) > 0:
        target = left_outliers[np.argmax(se[left_outliers])]
    else:
        target = outlier_idx[np.argmax(np.abs(effect[outlier_idx] - summary_effect))]
    ax.annotate(
        "Potential\npublication bias",
        xy=(effect[target], se[target]),
        xytext=(effect[target] + 0.25 * (np.nanmax(effect) - np.nanmin(effect)), se[target] + 0.09 * np.nanmax(se)),
        fontsize=9,
        color=RED,
        fontweight="medium",
        ha="left",
        arrowprops={"arrowstyle": "->", "color": RED, "lw": 1.5, "connectionstyle": "arc3,rad=-0.2"},
        path_effects=[pe.withStroke(linewidth=3, foreground=PAGE_BG)],
    )

# Subtle y-axis grid only
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Style
ax.set_ylim(se_bottom, 0)  # inverted: SE=0 (precise studies) at top, larger SE at bottom

ax.set_xlabel(EFFECT, fontsize=10, color=INK)
ax.set_ylabel(SE, fontsize=10, color=INK)

title = "funnel-meta-analysis · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(
    title,
    fontsize=title_fontsize,
    fontweight="medium",
    color=INK,
    path_effects=[pe.withStroke(linewidth=4, foreground=PAGE_BG, alpha=0.6)],
)

ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

leg = ax.legend(fontsize=8, loc="upper right")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
for handle in leg.legend_handles:  # equal, smaller scatter glyphs so circle and diamond stay apart
    if hasattr(handle, "set_sizes"):
        handle.set_sizes([60])

fig.subplots_adjust(left=0.10, right=0.95, top=0.91, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
