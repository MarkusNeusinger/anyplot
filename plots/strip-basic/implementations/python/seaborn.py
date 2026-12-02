""" anyplot.ai
strip-basic: Basic Strip Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
DEPARTMENT = "Department"  # role: category
SCORE = "Satisfaction Score"  # role: value

# Data — employee satisfaction scores by department
np.random.seed(42)
rows = []
for dept, groups in {
    "Engineering": [(78, 8, 35)],
    "Marketing": [(72, 12, 40)],
    "Sales": [(65, 6, 25), (80, 5, 15)],
    "HR": [(68, 10, 30)],
}.items():
    scores = np.clip(np.concatenate([np.random.normal(mu, sd, n) for mu, sd, n in groups]), 40, 100)
    rows.append(pd.DataFrame({DEPARTMENT: dept, SCORE: scores}))
df = pd.concat(rows, ignore_index=True)

# Plot
n_groups = df[DEPARTMENT].nunique()
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.stripplot(
    data=df,
    x=DEPARTMENT,
    y=SCORE,
    hue=DEPARTMENT,
    palette=IMPRINT_PALETTE[:n_groups],
    alpha=0.6,
    size=6,
    jitter=0.3,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    ax=ax,
    legend=False,
)

# Group means as diamond markers, no connecting line or error bars
sns.pointplot(
    data=df,
    x=DEPARTMENT,
    y=SCORE,
    color=INK,
    markers="D",
    markersize=8,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.5,
    linestyle="none",
    errorbar=None,
    ax=ax,
)

# Style
ax.set_title("strip-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(DEPARTMENT, fontsize=10, color=INK)
ax.set_ylabel(SCORE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.set_ylim(df[SCORE].min() - 5, df[SCORE].max() + 5)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
sns.despine(ax=ax)

# Legend for the group-mean marker
ax.plot([], [], marker="D", linestyle="none", color=INK, markersize=8, label="Group Mean")
ax.legend(fontsize=8, loc="upper right", framealpha=1)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
