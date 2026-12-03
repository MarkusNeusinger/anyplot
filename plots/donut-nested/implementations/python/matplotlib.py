"""anyplot.ai
donut-nested: Nested Donut Chart
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: parents take positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_SHARE = 0.0625  # outer segments below this share of the grand total are named in the legend only

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: level_1
CATEGORY = "Expense category"  # role: level_2
BUDGET = "Budget (thousand USD)"  # role: value

# Data: budget allocation, departments (inner ring) and their expense categories (outer ring)
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering"] * 3 + ["Marketing"] * 3 + ["Operations"] * 3 + ["Sales"] * 3,
        CATEGORY: [
            "Salaries",
            "Equipment",
            "Software",
            "Advertising",
            "Events",
            "Content",
            "Facilities",
            "Utilities",
            "Maintenance",
            "Travel",
            "Commissions",
            "Training",
        ],
        BUDGET: [450, 120, 80, 200, 150, 100, 180, 90, 60, 140, 220, 70],
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[BUDGET])
departments = list(df[DEPARTMENT].unique())
dept_totals = df.groupby(DEPARTMENT, sort=False)[BUDGET].sum().tolist()
outer_labels = df[CATEGORY].tolist()
outer_values = df[BUDGET].tolist()
dept_index = {dept: i for i, dept in enumerate(departments)}

inner_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(departments))]

# Outer ring reuses each department's hue with varying opacity per subcategory,
# so a category visually belongs to its parent while staying distinguishable.
outer_colors_with_alpha = []
for dept, rows in df.groupby(DEPARTMENT, sort=False):
    color = inner_colors[dept_index[dept]]
    rgb = tuple(int(color[j : j + 2], 16) / 255.0 for j in (1, 3, 5))
    alphas = np.linspace(0.5, 1.0, len(rows))
    outer_colors_with_alpha.extend((*rgb, alpha) for alpha in alphas)

# Square canvas for symmetric circular shapes: figsize=(6, 6) x dpi=400 -> 2400x2400 px
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Inner ring (departments)
inner_wedge_props = {"width": 0.4, "edgecolor": PAGE_BG, "linewidth": 2}
wedges_inner, _ = ax.pie(dept_totals, radius=0.6, colors=inner_colors, wedgeprops=inner_wedge_props, startangle=90)

# Outer ring (categories within departments)
outer_wedge_props = {"width": 0.35, "edgecolor": PAGE_BG, "linewidth": 1.5}
wedges_outer, _ = ax.pie(
    outer_values, radius=1.0, colors=outer_colors_with_alpha, wedgeprops=outer_wedge_props, startangle=90
)

# A thin halo behind wedge labels keeps them crisp against every segment shade
halo = [pe.withStroke(linewidth=3, foreground=PAGE_BG)]

# Department labels (inner ring) - bold, the largest data-label tier
for wedge, dept, total in zip(wedges_inner, departments, dept_totals, strict=True):
    angle = np.radians((wedge.theta2 + wedge.theta1) / 2)
    x, y = 0.42 * np.cos(angle), 0.42 * np.sin(angle)
    ax.text(
        x,
        y,
        f"{dept}\n${total:g}K",
        ha="center",
        va="center",
        fontsize=12,
        fontweight="bold",
        color=INK,
        path_effects=halo,
    )

# Category labels (outer ring) - regular weight, larger segments only
for wedge, label, value in zip(wedges_outer, outer_labels, outer_values, strict=True):
    if value >= LABEL_SHARE * sum(outer_values):  # label only the larger segments to avoid clutter
        angle = np.radians((wedge.theta2 + wedge.theta1) / 2)
        x, y = 0.82 * np.cos(angle), 0.82 * np.sin(angle)
        ax.text(x, y, f"{label}\n${value:g}K", ha="center", va="center", fontsize=8, color=INK, path_effects=halo)

# Custom legend: every department + category pair, colored by parent hue
legend_elements = [
    plt.Rectangle((0, 0), 1, 1, facecolor=inner_colors[dept_index[dept]], edgecolor=INK_SOFT, label=f"{dept}: {cat}")
    for dept, cat in zip(df[DEPARTMENT], df[CATEGORY], strict=True)
]
leg = ax.legend(
    handles=legend_elements,
    loc="center left",
    bbox_to_anchor=(1.0, 0.5),
    fontsize=8,
    frameon=True,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
    handlelength=1.2,
    handletextpad=0.6,
    borderaxespad=0.6,
)
leg.get_frame().set_linewidth(0.5)
plt.setp(leg.get_texts(), color=INK_SOFT)

# fig.suptitle (not ax.set_title) so the mandated title centers on the full canvas,
# not just the donut's axes, which is shifted left to leave room for the legend.
fig.suptitle(
    "donut-nested · python · matplotlib · anyplot.ai", x=0.5, y=0.965, fontsize=12, fontweight="medium", color=INK
)

ax.set_aspect("equal")
# Reserve room on the right for the legend instead of bbox_inches="tight" (which drifts canvas size).
# Height span matches the width span (both 0.64) and is centered vertically (top/bottom margins
# both 0.18) so aspect="equal" doesn't leave an asymmetric dead zone below the donut.
fig.subplots_adjust(left=0.02, right=0.66, top=0.82, bottom=0.18)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
