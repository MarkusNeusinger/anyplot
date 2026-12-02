""" anyplot.ai
slope-basic: Basic Slope Chart (Slopegraph)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_INCREASE = IMPRINT_PALETTE[0]  # Imprint palette position 1 — brand green, also reads as "gain"
COLOR_DECREASE = IMPRINT_PALETTE[4]  # Imprint palette position 5 — semantic anchor for loss/decrease

sns.set_theme(
    style="white",
    rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "axes.labelcolor": INK, "text.color": INK},
)

# Constants
INCREASE = "Increase"
DECREASE = "Decrease"

COMPANY = "Company"  # role: entity
Q1_REVENUE = "Q1 Revenue ($M)"  # role: value_start
Q4_REVENUE = "Q4 Revenue ($M)"  # role: value_end

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
# Tech company revenue comparison Q1 vs Q4 (four rank crossings)
df = pd.DataFrame(
    {
        COMPANY: ["StreamPeak", "DataCore", "CloudSync", "NetPulse", "CodeBase", "ByteFlow", "LogicGrid", "TechVault"],
        Q1_REVENUE: [50, 110, 165, 220, 275, 325, 378, 430],
        Q4_REVENUE: [95, 60, 230, 178, 335, 268, 415, 368],
    }
)

# Plot — landscape 3200×1800
table = df.sort_values(Q1_REVENUE).reset_index(drop=True)
table["direction"] = (table[Q4_REVENUE] > table[Q1_REVENUE]).map({True: INCREASE, False: DECREASE})
long = table.melt(
    id_vars=[COMPANY, "direction"], value_vars=[Q1_REVENUE, Q4_REVENUE], var_name="period", value_name="revenue"
)
long["x"] = (long["period"] == Q4_REVENUE).astype(int)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

palette = {INCREASE: COLOR_INCREASE, DECREASE: COLOR_DECREASE}

sns.lineplot(
    data=long,
    x="x",
    y="revenue",
    hue="direction",
    units=COMPANY,
    estimator=None,
    palette=palette,
    linewidth=2.2,
    marker="o",
    markersize=7,
    alpha=0.9,
    legend=False,
    ax=ax,
)

# Faint column guides — the two vertical "axes" the spec calls for, one per time point
ax.axvline(x=0, color=INK_SOFT, alpha=0.3, linewidth=1, zorder=1)
ax.axvline(x=1, color=INK_SOFT, alpha=0.3, linewidth=1, zorder=1)

# Endpoint labels double as the value axis (no separate y-axis needed). annotation_clip=False
# is required here: the default clip-to-axes-bbox behavior is what truncated "CodeBase"/"NetPulse"
# into "cdeBase"/"etPulse" in the previous render.
for _, row in table.iterrows():
    color = palette[row["direction"]]
    q1_val = int(row[Q1_REVENUE])
    q4_val = int(row[Q4_REVENUE])

    ax.annotate(
        f"{row[COMPANY]} ({q1_val})",
        xy=(0, q1_val),
        xytext=(-10, 0),
        textcoords="offset points",
        fontsize=9.5,
        color=color,
        ha="right",
        va="center",
        fontweight="medium",
        annotation_clip=False,
    )
    ax.annotate(
        f"({q4_val}) {row[COMPANY]}",
        xy=(1, q4_val),
        xytext=(10, 0),
        textcoords="offset points",
        fontsize=9.5,
        color=color,
        ha="left",
        va="center",
        fontweight="medium",
        annotation_clip=False,
    )

# Style — no shared y-axis: each column is its own vertical scale, per the spec's "vertical
# axes labeled with time point names" note, so a combined Revenue axis would be redundant.
ax.set_xticks([0, 1])
ax.set_xticklabels([Q1_REVENUE, Q4_REVENUE], fontsize=10, color=INK, fontweight="medium")
ax.xaxis.set_ticks_position("top")
ax.xaxis.set_label_position("top")
ax.tick_params(axis="x", top=True, bottom=False, labeltop=True, labelbottom=False, length=0, pad=10)
ax.set_xlabel("")
ax.set_ylabel("")
ax.set_yticks([])
for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_xlim(-0.15, 1.15)

y_min = min(df[Q1_REVENUE].min(), df[Q4_REVENUE].min())
y_max = max(df[Q1_REVENUE].max(), df[Q4_REVENUE].max())
y_padding = (y_max - y_min) * 0.10
ax.set_ylim(y_min - y_padding, y_max + y_padding)

fig.suptitle("slope-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.97)

legend_elements = [
    Line2D([0], [0], color=COLOR_INCREASE, linewidth=2.2, marker="o", markersize=6, label=INCREASE),
    Line2D([0], [0], color=COLOR_DECREASE, linewidth=2.2, marker="o", markersize=6, label=DECREASE),
]
fig.legend(
    handles=legend_elements,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.90),
    ncol=2,
    frameon=False,
    fontsize=9,
    labelcolor=INK,
)

fig.subplots_adjust(left=0.26, right=0.74, top=0.78, bottom=0.06)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
