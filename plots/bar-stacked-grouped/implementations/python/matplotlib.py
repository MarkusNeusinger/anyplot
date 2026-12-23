""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
WARD = "Hospital ward"  # role: category
YEAR = "Year"  # role: group
ROUTE = "Admission route"  # role: component
ADMISSIONS = "Admissions (patients)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("admissions.csv")
wards = ["Cardiology", "Oncology", "Orthopedics", "Pediatrics"]
years = ["2023", "2024", "2025"]
routes = ["Emergency", "Elective", "Day case", "Transfer"]
admissions = {
    "Cardiology": [[1840, 960, 420, 310], [1925, 1010, 515, 290], [2010, 1080, 640, 275]],
    "Oncology": [[620, 1480, 1350, 180], [655, 1530, 1520, 170], [690, 1575, 1710, 165]],
    "Orthopedics": [[1120, 1650, 380, 140], [1090, 1810, 470, 135], [1150, 1960, 560, 120]],
    "Pediatrics": [[1560, 540, 0, 95], [1610, 575, 260, 90], [1580, 610, 410, 85]],
}
df = pd.DataFrame(
    [
        {WARD: ward, YEAR: year, ROUTE: route, ADMISSIONS: value}
        for ward in wards
        for year, values in zip(years, admissions[ward], strict=True)
        for route, value in zip(routes, values, strict=True)
    ]
)

# Plot: reads only df and the constants above
categories = list(df[WARD].unique())
groups = list(df[YEAR].unique())
components = list(df[ROUTE].unique())
table = df.pivot_table(index=[WARD, YEAR], columns=ROUTE, values=ADMISSIONS, sort=False, aggfunc="sum")
table = table.reindex(index=pd.MultiIndex.from_product([categories, groups]), columns=components)

stack_width = 0.8 / len(groups)
centers = np.arange(len(categories), dtype=float)
offsets = (np.arange(len(groups)) - (len(groups) - 1) / 2) * stack_width * 1.04
positions = (centers[:, None] + offsets[None, :]).ravel()
segments = table.to_numpy(dtype=float)
totals = np.nansum(segments, axis=1)
top = np.nanmax(totals)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bottoms = np.zeros(len(positions))
for i, component in enumerate(components):
    values = segments[:, i]
    drawn = np.nan_to_num(values, nan=0.0) > 0
    ax.bar(
        positions[drawn],
        values[drawn],
        stack_width,
        bottom=bottoms[drawn],
        color=IMPRINT_PALETTE[i],
        edgecolor=PAGE_BG,
        linewidth=0.8,
        label=component,
        zorder=3,
    )
    bottoms += np.nan_to_num(values, nan=0.0)

for x, total in zip(positions, totals, strict=True):
    ax.text(x, total + top * 0.012, f"{total:,.0f}", ha="center", va="bottom", fontsize=6.5, color=INK_SOFT)

# Two-tier x axis: group label under each stack, category label centred under each cluster
ax.set_xticks(positions, [year for _ in categories for year in groups])
ax.tick_params(axis="x", length=0, labelsize=8, colors=INK_SOFT, pad=4)
cluster_axis = ax.secondary_xaxis("bottom")
cluster_axis.set_xticks(centers, categories)
cluster_axis.tick_params(axis="x", length=0, labelsize=10, colors=INK, pad=18)
cluster_axis.spines["bottom"].set_visible(False)
for label in cluster_axis.get_xticklabels():
    label.set_fontweight("semibold")

# Style
title = "Hospital Admissions by Route · bar-stacked-grouped · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=12)
ax.set_ylabel(ADMISSIONS, fontsize=10, color=INK)
cluster_axis.set_xlabel(f"{WARD} · stacks by {YEAR.lower()}", fontsize=10, color=INK, labelpad=6)
ax.set_ylim(0, top * 1.08)
ax.set_xlim(positions[0] - stack_width * 1.2, positions[-1] + stack_width * 1.2)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, length=0)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

handles, labels = ax.get_legend_handles_labels()
leg = ax.legend(
    handles[::-1],
    labels[::-1],
    title=ROUTE,
    fontsize=8,
    title_fontsize=8,
    loc="upper left",
    bbox_to_anchor=(1.01, 1.0),
    frameon=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.6)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

fig.subplots_adjust(left=0.08, right=0.83, top=0.9, bottom=0.17)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
