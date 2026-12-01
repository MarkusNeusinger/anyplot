"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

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
LIKELIHOOD_LABELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain"]
IMPACT_LABELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]
CRITICAL_SCORE = 16  # risks scoring at least this get an emphasis ring
MARKERS = ["o", "s", "D", "^"]  # one shape per category, redundant with color
# Semantic risk ramp from Imprint anchors: green (Low) -> amber (Medium) -> ochre (High) -> red (Critical)
ZONES = [
    ("Low (1–4)", "#009E73"),
    ("Medium (5–9)", ANYPLOT_AMBER),
    ("High (10–16)", "#BD8233"),
    ("Critical (20–25)", "#AE3030"),
]
# Slight in-cell jitter by the number of risks that share a cell
OFFSETS = {1: [(0.0, 0.0)], 2: [(-0.18, 0.2), (0.18, -0.2)], 3: [(-0.22, 0.24), (0.22, 0.0), (-0.22, -0.24)]}

# Columns: set these to your table's column names
RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
df = pd.DataFrame(
    {
        RISK: [
            "Srv Outage",
            "Data Breach",
            "Over Budget",
            "Staff Loss",
            "Vendor Fail",
            "Scope Creep",
            "Reg. Change",
            "Cyber Attack",
            "Supply Delay",
            "Mkt Shift",
            "Power Fail",
            "Disputes",
            "Defects",
            "Deadline",
            "IP Theft",
        ],
        LIKELIHOOD: [2, 2, 4, 3, 2, 5, 3, 3, 4, 3, 1, 2, 3, 4, 1],
        IMPACT: [4, 5, 3, 3, 3, 2, 4, 5, 4, 2, 3, 2, 3, 2, 5],
        CATEGORY: [
            "Technical",
            "Technical",
            "Financial",
            "Operational",
            "Operational",
            "Project",
            "Financial",
            "Technical",
            "Operational",
            "Financial",
            "Technical",
            "Financial",
            "Project",
            "Project",
            "Technical",
        ],
    }
)

# Plot: reads only df and the constants above
n_rows, n_cols = len(LIKELIHOOD_LABELS), len(IMPACT_LABELS)
risk_scores = np.outer(np.arange(1, n_rows + 1), np.arange(1, n_cols + 1))
cmap = LinearSegmentedColormap.from_list("risk_imprint", [color for _, color in ZONES], N=256)

categories = list(df[CATEGORY].unique())
cat_colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}
cat_markers = {cat: MARKERS[i % len(MARKERS)] for i, cat in enumerate(categories)}

marks = df.copy()
marks["score"] = marks[LIKELIHOOD] * marks[IMPACT]
marks["n_in_cell"] = marks.groupby([LIKELIHOOD, IMPACT])[RISK].transform("size").fillna(1).astype(int)
marks["slot"] = marks.groupby([LIKELIHOOD, IMPACT]).cumcount().astype(int)
offsets = marks.apply(lambda r: OFFSETS[min(r["n_in_cell"], max(OFFSETS))][r["slot"] % max(OFFSETS)], axis=1)
marks["x"] = marks[IMPACT] - 0.5 + offsets.str[0]
marks["y"] = marks[LIKELIHOOD] - 0.5 + offsets.str[1]
marks["size"] = 70 + 125 * marks["score"] / marks["score"].max()

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.subplots_adjust(left=0.15, right=0.88, top=0.90, bottom=0.25)

sns.heatmap(
    risk_scores,
    annot=False,
    cmap=cmap,
    vmin=risk_scores.min(),
    vmax=risk_scores.max(),
    linewidths=1.8,
    linecolor=PAGE_BG,
    cbar_kws={"shrink": 0.9, "pad": 0.03, "aspect": 24},
    square=True,
    ax=ax,
)
ax.invert_yaxis()  # likelihood grows upward

# Score in the top-right corner of each cell
for i in range(n_rows):
    for j in range(n_cols):
        ax.text(
            j + 0.92,
            i + 0.9,
            str(risk_scores[i, j]),
            ha="right",
            va="top",
            fontsize=7,
            fontweight="bold",
            color=INK,
            alpha=0.45,
            zorder=2,
        )

# Markers per category, one scale across categories
for cat in categories:
    sns.scatterplot(
        data=marks[marks[CATEGORY] == cat],
        x="x",
        y="y",
        size="size",
        sizes=(marks["size"].min(), marks["size"].max()),
        color=cat_colors[cat],
        marker=cat_markers[cat],
        edgecolor=PAGE_BG,
        linewidth=1.5,
        legend=False,
        ax=ax,
        zorder=5,
    )

critical = marks[marks["score"] >= CRITICAL_SCORE]
ax.scatter(
    critical["x"], critical["y"], s=critical["size"] + 110, facecolors="none", edgecolors=INK, linewidths=1.6, zorder=4
)

# Labels below each marker, inside the cell
for _, row in marks.iterrows():
    ax.text(
        row["x"],
        row["y"] - 0.13,
        row[RISK],
        ha="center",
        va="top",
        fontsize=5.5,
        fontweight="bold",
        color=INK,
        zorder=6,
        clip_on=True,
        bbox={"boxstyle": "round,pad=0.12", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.85},
    )

# Keep the view on the 5x5 grid whatever the ratings hold
ax.set_xlim(0, n_cols)
ax.set_ylim(0, n_rows)
ax.set_xticklabels(IMPACT_LABELS, fontsize=7, color=INK_SOFT)
ax.set_yticklabels(LIKELIHOOD_LABELS, fontsize=7, rotation=0, color=INK_SOFT)
ax.set_xlabel(IMPACT, fontsize=10, labelpad=6, color=INK)
ax.set_ylabel(LIKELIHOOD, fontsize=10, labelpad=6, color=INK)

title = "heatmap-risk-matrix · python · seaborn · anyplot.ai"
title_fontsize = max(8, round(12 * min(1.0, 67 / len(title))))
fig.suptitle(title, fontsize=title_fontsize, fontweight="bold", color=INK, y=0.96)

cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.set_label("Risk score (likelihood × impact)", fontsize=8, color=INK)
cbar.outline.set_linewidth(0.5)
cbar.outline.set_edgecolor(INK_SOFT)

# Legend under the plot: categories, zones and the critical ring
handles = [
    plt.Line2D(
        [0],
        [0],
        marker=cat_markers[cat],
        color="none",
        markerfacecolor=cat_colors[cat],
        markersize=8,
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
        label=cat,
    )
    for cat in categories
]
handles.append(
    plt.Line2D(
        [0],
        [0],
        marker="o",
        color="none",
        markerfacecolor="none",
        markersize=9,
        markeredgecolor=INK,
        markeredgewidth=1.5,
        label="Critical risk",
    )
)
zone_handles = [mpatches.Patch(facecolor=c, edgecolor=INK_MUTED, linewidth=0.7, label=lbl) for lbl, c in ZONES]
leg_kw = {
    "fontsize": 7,
    "labelspacing": 0.5,
    "title_fontsize": 8,
    "framealpha": 0.95,
    "fancybox": False,
    "borderpad": 0.7,
}
leg_cat = ax.legend(
    handles=handles,
    title=CATEGORY,
    loc="upper left",
    bbox_to_anchor=(-0.05, -0.19),
    ncol=2,
    columnspacing=1.0,
    **leg_kw,
)
ax.add_artist(leg_cat)
leg_zone = ax.legend(
    handles=zone_handles, title="Risk zone", loc="upper left", bbox_to_anchor=(0.52, -0.19), ncol=2, **leg_kw
)
for leg in (leg_cat, leg_zone):
    leg.get_title().set_fontweight("bold")
    leg.get_title().set_color(INK)
    for text in leg.get_texts():
        text.set_color(INK_SOFT)

sns.despine(ax=ax, left=True, bottom=True)

# Margins are set by subplots_adjust, so no tight_layout; no bbox_inches to keep 2400x2400
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
