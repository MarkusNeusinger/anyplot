"""anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Seaborn theme with Imprint chrome tokens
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
        "grid.alpha": 0.12,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
TARGET = 20  # retention threshold (%) drawn as a dashed reference line

# Columns: set these to your table's column names
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retained Users (%)"  # role: retention_rate
COHORT = "Signup Cohort"  # role: cohort
COHORT_SIZE = "Cohort size"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)

cohorts = {"Jan 2025": 1245, "Feb 2025": 1380, "Mar 2025": 1510, "Apr 2025": 1420, "May 2025": 1605}
weeks = np.arange(0, 13)
decay_rates = [0.18, 0.16, 0.14, 0.12, 0.10]
floors = [8, 10, 14, 18, 22]
n_sims = 50  # simulated runs per cohort, so seaborn can draw 95% CI bands

records = []
for (cohort_label, cohort_size), decay, floor in zip(cohorts.items(), decay_rates, floors, strict=True):
    for _ in range(n_sims):
        sim_decay = max(0.05, decay + np.random.normal(0, 0.018))
        retention = 100 * np.exp(-sim_decay * weeks) + floor * (1 - np.exp(-0.3 * weeks))
        retention[0] = 100.0
        noise = np.random.normal(0, 1.5, len(weeks))
        noise[0] = 0
        retention = np.clip(retention + noise, 0, 100)
        for w, r in zip(weeks, retention, strict=True):
            records.append({WEEK: w, RETENTION: r, COHORT: cohort_label, COHORT_SIZE: cohort_size})

df = pd.DataFrame(records)

# Plot: reads only df and the constants above
plot_df = df.copy()
plot_df[COHORT] = [f"{label} (n={size:,})" for label, size in zip(df[COHORT], df[COHORT_SIZE], strict=True)]
cohort_labels = list(plot_df[COHORT].unique())
n_cohorts = len(cohort_labels)

# Endpoint comparison: mean retention at the last week, oldest vs newest cohort
last_week = df[WEEK].max()
final_mean = plot_df[plot_df[WEEK] == last_week].groupby(COHORT, sort=False)[RETENTION].mean()
oldest_mean = final_mean.iloc[0]
newest_mean = final_mean.iloc[-1]
delta_pp = newest_mean - oldest_mean
mid_y = (oldest_mean + newest_mean) / 2

# Canvas — 3200 × 1800 px (landscape, no bbox_inches to preserve exact size)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# errorbar=("ci", 95) is seaborn's built-in statistical CI band, drawn natively
sns.lineplot(
    data=plot_df,
    x=WEEK,
    y=RETENTION,
    hue=COHORT,
    hue_order=cohort_labels,
    palette=IMPRINT_PALETTE[:n_cohorts],
    linewidth=2.5,
    errorbar=("ci", 95),
    ax=ax,
)

# Target reference line behind the curves
ax.axhline(y=TARGET, color=INK_MUTED, linestyle="--", linewidth=0.9, alpha=0.7, zorder=1)
ax.text(
    df[WEEK].min() + 0.3, TARGET - 3, f"{TARGET}% target", fontsize=8, color=INK_MUTED, va="center", fontstyle="italic"
)

# Improvement annotation: oldest-to-newest cohort gap at the last week
ax.annotate(
    "",
    xy=(last_week, oldest_mean),
    xytext=(last_week, newest_mean),
    arrowprops={"arrowstyle": "<->", "color": INK_SOFT, "lw": 1.0},
)
ax.text(
    last_week + 0.25,
    mid_y,
    f"+{delta_pp:.0f}pp\nimprovement",
    fontsize=8,
    fontweight="bold",
    color=INK_SOFT,
    va="center",
    ha="left",
    linespacing=1.3,
)

# Style
title = "line-retention-cohort · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(WEEK, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(RETENTION, fontsize=10, color=INK, labelpad=8)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.set_xlim(df[WEEK].min() - 0.3, last_week + 2.2)
ax.set_ylim(0, 108)
ax.set_xticks(np.sort(df[WEEK].unique()))

ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)
ax.xaxis.grid(False)

sns.despine(ax=ax, left=True, bottom=False)

# Legend with Imprint chrome tokens
legend = ax.legend(title=COHORT, fontsize=8, title_fontsize=9, frameon=True, loc="upper right")
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_frame().set_linewidth(0.5)
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

# Save — no bbox_inches to preserve exact 3200×1800 canvas
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
