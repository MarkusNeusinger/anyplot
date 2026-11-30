""" anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-11-30
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions; Low and High Scenario take positions 1 and 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TOP_DRIVERS = 3  # how many of the widest bars get bold labels
NARROW_RANGE_SHARE = 0.14  # bars narrower than this share of the widest get wider label nudges

# Columns: set these to your table's column names
PARAMETER = "Parameter"  # role: parameter
LOW = "NPV at low input ($M)"  # role: low_value
HIGH = "NPV at high input ($M)"  # role: high_value
BASE = "Base-case NPV ($M)"  # role: base_value

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
# NPV sensitivity analysis for a capital investment project ($M)
df = pd.DataFrame(
    {
        PARAMETER: [
            "Discount Rate",
            "Revenue Growth",
            "Initial CapEx",
            "Operating Costs",
            "Tax Rate",
            "Terminal Value",
            "Working Capital",
            "Inflation Rate",
            "Project Duration",
            "Salvage Value",
        ],
        LOW: [17.0, 7.6, 14.7, 15.2, 14.0, 10.3, 13.2, 13.4, 11.4, 11.9],
        HIGH: [8.9, 18.4, 10.8, 10.1, 11.1, 15.6, 11.6, 11.7, 13.9, 13.1],
        BASE: [12.5] * 10,
    }
)

# Plot: reads only df and the constants above
base_npv = df[BASE].iloc[0]
table = df.assign(_range=(df[HIGH] - df[LOW]).abs()).sort_values("_range", kind="stable").reset_index(drop=True)
parameters = table[PARAMETER].tolist()
low_npv = table[LOW].to_numpy()
high_npv = table[HIGH].to_numpy()
sorted_range = table["_range"].to_numpy()  # widest bar last, so it lands at the top

low_delta = low_npv - base_npv
high_delta = high_npv - base_npv

n = len(table)
y_pos = np.arange(n)

# Intensity gradient — wider bars are more saturated; floor at 0.55 keeps narrow bars visible
range_norm = np.nan_to_num(sorted_range / np.nanmax(sorted_range), nan=0.0)
alphas = 0.55 + 0.45 * range_norm

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for i in range(n):
    ax.barh(
        y_pos[i],
        low_delta[i],
        left=base_npv,
        height=0.62,
        color=IMPRINT_PALETTE[0],
        alpha=alphas[i],
        label="Low Scenario" if i == n - 1 else None,
        edgecolor=PAGE_BG,
        linewidth=0.5,
    )
    ax.barh(
        y_pos[i],
        high_delta[i],
        left=base_npv,
        height=0.62,
        color=IMPRINT_PALETTE[1],
        alpha=alphas[i],
        label="High Scenario" if i == n - 1 else None,
        edgecolor=PAGE_BG,
        linewidth=0.5,
    )

# Bar-end value labels with PathEffects halos for legibility
label_halo = [pe.withStroke(linewidth=2.5, foreground=PAGE_BG)]

for i in range(n):
    is_top = i >= n - TOP_DRIVERS
    lsize = 9 if is_top else 8
    lweight = "bold" if is_top else "medium"

    # Wider nudge for narrow bars so label pairs don't crowd together
    nudge = 0.30 if sorted_range[i] < NARROW_RANGE_SHARE * np.nanmax(sorted_range) else 0.12

    lx = low_npv[i]
    lo = -nudge if low_delta[i] < 0 else nudge
    lh = "right" if low_delta[i] < 0 else "left"
    ax.text(
        lx + lo,
        y_pos[i],
        f"${lx:.1f}M",
        va="center",
        ha=lh,
        fontsize=lsize,
        fontweight=lweight,
        color=IMPRINT_PALETTE[0],
        path_effects=label_halo,
    )

    hx = high_npv[i]
    ho = nudge if high_delta[i] > 0 else -nudge
    hh = "left" if high_delta[i] > 0 else "right"
    ax.text(
        hx + ho,
        y_pos[i],
        f"${hx:.1f}M",
        va="center",
        ha=hh,
        fontsize=lsize,
        fontweight=lweight,
        color=IMPRINT_PALETTE[1],
        path_effects=label_halo,
    )

# Base case reference line with styled annotation box (FancyBboxPatch via bbox kwarg)
ax.axvline(x=base_npv, color=INK_SOFT, linewidth=1.5, linestyle="-", zorder=3)
ax.text(
    base_npv + 0.10,
    n - 0.65,
    f"Base: ${base_npv:.1f}M",
    fontsize=8,
    fontweight="bold",
    color=INK,
    ha="left",
    va="center",
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.3"},
)

# X-axis dollar tick formatting
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}M"))

# Style — bold y-tick labels for top drivers
ax.set_yticks(y_pos)
ytick_labels = ax.set_yticklabels(parameters, fontsize=8, color=INK_SOFT)
for i in range(n):
    if i >= n - TOP_DRIVERS:
        ytick_labels[i].set_fontweight("bold")
        ytick_labels[i].set_fontsize(9)
        ytick_labels[i].set_color(INK)

title = "bar-tornado-sensitivity · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

ax.set_xlabel("Net Present Value ($M)", fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.tick_params(axis="y", length=0, colors=INK_SOFT, labelcolor=INK_SOFT)

leg = ax.legend(fontsize=8, loc="lower right", frameon=True)
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)
ax.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Tight x-limits — minimize excess padding while leaving room for bar-end labels
x_min = min(np.nanmin(low_npv), np.nanmin(high_npv))
x_max = max(np.nanmax(low_npv), np.nanmax(high_npv))
x_span = x_max - x_min
ax.set_xlim(x_min - 0.14 * x_span, x_max + 0.14 * x_span)

fig.subplots_adjust(left=0.20, right=0.96, top=0.93, bottom=0.12)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
