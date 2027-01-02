"""anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first categorical series is ALWAYS brand green
BRAND = "#009E73"  # Low Scenario
LAVENDER = "#C475FD"  # High Scenario (Imprint position 2)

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
PARAMETER = "Input Parameter"  # role: parameter
LOW_VALUE = "NPV at low input ($M)"  # role: low_value
HIGH_VALUE = "NPV at high input ($M)"  # role: high_value
BASE_VALUE = "Base case NPV ($M)"  # role: base_value

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
# NPV sensitivity of a capital investment: resulting NPV when each parameter is set to its low / high value.
# Some parameters invert (a lower discount rate, labor cost, investment, working capital, material cost
# or tax rate -> higher NPV).
df = pd.DataFrame(
    {
        PARAMETER: [
            "Discount Rate",
            "Revenue Growth",
            "Material Cost",
            "Labor Cost",
            "Tax Rate",
            "Initial Investment",
            "Operating Margin",
            "Terminal Value",
            "Working Capital",
            "Inflation Rate",
        ],
        LOW_VALUE: 120.0 + np.array([32, -30, 22, 22, 10, 11, -10, -8, 6, -3], dtype=float),
        HIGH_VALUE: 120.0 + np.array([-38, 28, -18, -18, -8, -14, 13, 9, -5, 4], dtype=float),
        BASE_VALUE: 120.0,
    }
)

# Plot: reads only df and the constants above
LOW_LABEL, HIGH_LABEL = "Low Scenario", "High Scenario"
base_npv = df[BASE_VALUE].iloc[0]

# Sort by total impact range so the widest bar lands at the top (tornado shape).
table = df.assign(_range=(df[HIGH_VALUE] - df[LOW_VALUE]).abs()).sort_values("_range", ascending=False, kind="stable")
parameters = table[PARAMETER].tolist()
low_values = table[LOW_VALUE].to_numpy()
high_values = table[HIGH_VALUE].to_numpy()
low_delta = low_values - table[BASE_VALUE].to_numpy()
high_delta = high_values - table[BASE_VALUE].to_numpy()

# Long-form frame for seaborn's hue API: bars diverge from the base-case reference line
long_df = pd.concat(
    [
        pd.DataFrame({PARAMETER: parameters, "delta": low_delta, "scenario": LOW_LABEL}),
        pd.DataFrame({PARAMETER: parameters, "delta": high_delta, "scenario": HIGH_LABEL}),
    ],
    ignore_index=True,
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.barplot(
    data=long_df,
    y=PARAMETER,
    x="delta",
    hue="scenario",
    hue_order=[LOW_LABEL, HIGH_LABEL],
    palette=[BRAND, LAVENDER],
    dodge=False,
    edgecolor=PAGE_BG,
    linewidth=0.6,
    zorder=2,
    ax=ax,
)

# Base case reference line (neutral / baseline anchor)
ax.axvline(x=0, color=INK, linewidth=1.2, linestyle="--", zorder=3)
ax.annotate(
    f"Base case  ${base_npv:.0f}M",
    xy=(0, 0),
    xytext=(5, 14),
    textcoords="offset points",
    fontsize=7.5,
    fontstyle="italic",
    color=INK_MUTED,
    ha="left",
    va="bottom",
    annotation_clip=False,
)

# Bar-end value labels: resulting NPV at each scenario end
for i in range(len(parameters)):
    ld, hd = low_delta[i], high_delta[i]
    lv, hv = low_values[i], high_values[i]
    left_x, right_x = min(ld, hd), max(ld, hd)
    left_v, right_v = (lv, hv) if ld <= hd else (hv, lv)
    ax.text(left_x - 1.0, i, f"${left_v:.0f}M", va="center", ha="right", fontsize=8, color=INK_SOFT)
    ax.text(right_x + 1.0, i, f"${right_v:.0f}M", va="center", ha="left", fontsize=8, color=INK_SOFT)

# Relabel x ticks to absolute NPV values
ticks = ax.get_xticks()
ax.set_xticks(ticks)
ax.set_xticklabels([f"${t + base_npv:.0f}" for t in ticks])

# Emphasize the most impactful parameters: the three widest ranges, ties included
cutoff = np.sort(table["_range"].to_numpy())[::-1][:3].min()
for label, rng in zip(ax.get_yticklabels(), table["_range"], strict=False):
    if rng >= cutoff:
        label.set_fontweight("bold")
        label.set_color(INK)

# Style
ax.set_xlabel("Net Present Value ($M)", fontsize=10, color=INK)
ax.set_ylabel(PARAMETER, fontsize=10, color=INK)
ax.set_title(
    "bar-tornado-sensitivity · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=22
)
ax.tick_params(axis="both", labelsize=8)
ax.margins(x=0.12)

sns.despine(left=True, bottom=False, ax=ax)
ax.yaxis.grid(False)
ax.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

ax.legend(fontsize=8, frameon=False, loc="lower right")

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
