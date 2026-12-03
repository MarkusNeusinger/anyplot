""" anyplot.ai
box-notched: Notched Box Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette - all eight positions, one per group in order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SUITE = "Test Suite"  # role: category
RATE = "Success Rate (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("tests.csv")
np.random.seed(42)
unit_tests = np.clip(np.random.normal(loc=97, scale=2, size=65), 90, 100)
integration_tests = np.clip(np.random.normal(loc=87, scale=8, size=60), 70, 100)
system_tests = np.clip(np.random.normal(loc=85, scale=9, size=55), 65, 100)
e2e_tests = np.clip(np.concatenate([np.random.normal(loc=78, scale=10, size=50), [98, 99, 45, 42]]), 30, 100)
load_tests = np.clip(np.random.normal(loc=75, scale=12, size=45), 40, 100)
samples = {
    "Unit Tests": unit_tests,
    "Integration Tests": integration_tests,
    "System Tests": system_tests,
    "E2E Tests": e2e_tests,
    "Load Tests": load_tests,
}
df = pd.DataFrame(
    {SUITE: np.repeat(list(samples), [len(v) for v in samples.values()]), RATE: np.concatenate(list(samples.values()))}
)

# Plot: reads only df and the constants above
groups = list(df.groupby(SUITE, sort=False))
test_suites = [name for name, _ in groups]
data = [rows[RATE].dropna().to_numpy() for _, rows in groups]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Create notched boxplot; showmeans overlays a mean marker so viewers can
# compare central tendency against the median line (useful for the
# right-skewed E2E/Load suites, where outliers pull the mean off the median)
bp = ax.boxplot(
    data,
    notch=True,
    patch_artist=True,
    tick_labels=test_suites,
    widths=0.6,
    showfliers=True,
    showmeans=True,
    flierprops={"marker": "o", "markerfacecolor": INK_SOFT, "markersize": 7, "alpha": 0.6},
    medianprops={"color": INK, "linewidth": 2.5},
    meanprops={
        "marker": "D",
        "markerfacecolor": PAGE_BG,
        "markeredgecolor": INK,
        "markeredgewidth": 1.5,
        "markersize": 7,
    },
    whiskerprops={"color": INK_SOFT, "linewidth": 1.5},
    capprops={"color": INK_SOFT, "linewidth": 1.5},
    boxprops={"color": INK_SOFT, "linewidth": 1.25},
)

# Apply colors to boxes
for i, patch in enumerate(bp["boxes"]):
    patch.set_facecolor(IMPRINT[i % len(IMPRINT)])
    patch.set_alpha(0.75)
    patch.set_edgecolor(INK_SOFT)
    patch.set_linewidth(1.25)

# Labels and styling
ax.set_xlabel(SUITE, fontsize=10, color=INK)
ax.set_ylabel(RATE, fontsize=10, color=INK)
ax.set_title("box-notched · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Add annotation explaining notches; xytext uses axes-fraction coords so the
# callout stays clear of the title above the axes regardless of data range
# Callout target: the box with the highest median
medians = [np.median(v) for v in data]
top = int(np.argmax(medians))
ax.annotate(
    "Non-overlapping notches suggest\nsignificant median difference",
    xy=(top + 1, medians[top]),
    xycoords="data",
    xytext=(0.2, 0.9),
    textcoords="axes fraction",
    fontsize=8,
    color=INK,
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.2},
    bbox={"boxstyle": "round,pad=0.5", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
