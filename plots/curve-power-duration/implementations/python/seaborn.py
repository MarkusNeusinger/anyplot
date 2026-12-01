"""anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-06-13
"""

import os
import sys


# Remove the script's directory from sys.path so 'import seaborn' resolves
# to the installed package rather than this file.
if sys.path and sys.path[0] in ("", os.path.dirname(os.path.abspath(__file__))):
    sys.path.pop(0)

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # empirical MMP curve — position 1
MODEL_COLOR = IMPRINT_PALETTE[1]  # CP model fit — position 2 (lavender)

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
sns.set_context("notebook", font_scale=0.85)

# Constants
DURATION_TICKS = {1: "1 s", 5: "5 s", 30: "30 s", 60: "1 min", 300: "5 min", 1200: "20 min", 3600: "1 h", 18000: "5 h"}
REFERENCE_DURATIONS = {5: "5 s sprint", 60: "1 min", 300: "5 min", 1200: "20 min"}  # the spec's reference efforts
MODEL_FIT_FROM_S = 30  # the CP model holds from about 30 s upward

# Columns: set these to your table's column names
DURATION = "Duration"  # role: duration_s
POWER = "Power (W)"  # role: power_w
MODEL_POWER = "CP model power (W)"  # role: model_power_w

# Data: replace this block with your own table, for example df = pd.read_csv("mmp.csv")
# Well-trained cyclist: CP ~ 280 W, W' ~ 21 kJ, neuromuscular peak capped at 1100 W
np.random.seed(42)
cp_true, w_prime_true, peak_cap = 280, 21000, 1100
durations = np.logspace(0, np.log10(18000), 50)
power = np.minimum(cp_true + w_prime_true / durations, peak_cap) + np.random.normal(0, 9, size=len(durations))
for i in range(1, len(power)):
    power[i] = min(power[i], power[i - 1])  # a mean-maximal curve never rises
model_power = np.where(durations >= MODEL_FIT_FROM_S, cp_true + w_prime_true / durations, np.nan)
df = pd.DataFrame({DURATION: durations, POWER: power, MODEL_POWER: model_power})

# Plot: reads only df and the constants above
# Critical power and W' recovered from the model column: P = CP + W' / t is linear in 1 / t
fitted = df.dropna(subset=[DURATION, MODEL_POWER])
has_model = len(fitted) > 1
if has_model:
    w_prime, cp = np.polyfit(1 / fitted[DURATION], fitted[MODEL_POWER], 1)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Empirical MMP curve (primary series, Imprint brand green)
sns.lineplot(
    data=df, x=DURATION, y=POWER, ax=ax, errorbar=None, color=BRAND, linewidth=2.5, label="Mean-maximal power (MMP)"
)

if has_model:
    # CP model overlay: dashed, Imprint position 2
    sns.lineplot(
        data=fitted,
        x=DURATION,
        y=MODEL_POWER,
        ax=ax,
        errorbar=None,
        color=MODEL_COLOR,
        linewidth=1.8,
        linestyle="--",
        label=f"CP model  (CP = {cp:.0f} W, W\u2032 = {w_prime / 1000:.0f} kJ)",
        zorder=3,
    )

    # CP asymptote reference line, labelled just below it (x in axes fraction)
    ax.axhline(cp, color=INK_MUTED, linewidth=1.0, linestyle=":", alpha=0.75, zorder=2)
    ax.text(
        0.65,
        cp,
        f"CP = {cp:.0f} W",
        color=INK_MUTED,
        fontsize=7.5,
        ha="center",
        va="top",
        transform=ax.get_yaxis_transform(),
    )

# Reference duration markers, labelled along the top edge (y in axes fraction)
for t, label in REFERENCE_DURATIONS.items():
    ax.axvline(t, color=INK_SOFT, linewidth=0.9, linestyle="--", alpha=0.5, zorder=1)
    ax.text(
        t,
        0.985,
        label,
        color=INK_SOFT,
        fontsize=8,
        ha="center",
        va="top",
        transform=ax.get_xaxis_transform(),
        bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    )

# X-axis: log scale with human-readable duration labels
ax.set_xscale("log")
shown = [t for t in DURATION_TICKS if df[DURATION].min() <= t <= df[DURATION].max()]
ax.set_xticks(shown)
ax.set_xticklabels([DURATION_TICKS[t] for t in shown])
ax.xaxis.set_minor_locator(ticker.NullLocator())
ax.set_xlim(df[DURATION].min() * 0.8, df[DURATION].max() * 1.2)
ax.set_ylim(df[POWER].min() * 0.8, df[POWER].max() * 1.22)

# Style
title = "curve-power-duration · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(DURATION, fontsize=10, color=INK)
ax.set_ylabel(POWER, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Legend — lower left keeps it clear of the reference-duration labels at the top
legend = ax.legend(fontsize=8, loc="lower left", facecolor=ELEVATED_BG, edgecolor=INK_SOFT, framealpha=0.9)
for text in legend.get_texts():
    text.set_color(INK)

fig.subplots_adjust(left=0.10, right=0.97, top=0.92, bottom=0.14)

# Save — bbox_inches must stay default (None) per seaborn canvas rule
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
