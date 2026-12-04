""" anyplot.ai
donut-nested: Nested Donut Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order; each parent takes one position)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_MIN_SHARE = 0.05  # outer segments below this share of the total are named only in the legend

# Columns
DEPARTMENT = "Department"  # role: level_1
CATEGORY = "Expense category"  # role: level_2
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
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

# Plot
departments = list(df[DEPARTMENT].unique())
dept_totals = df.groupby(DEPARTMENT, sort=False)[BUDGET].sum().to_numpy()
total = dept_totals.sum()

# Outer ring reuses each department's hue with rising opacity per category,
# so a category visually belongs to its parent while staying distinguishable.
outer_colors = []
for i, (_, rows) in enumerate(df.groupby(DEPARTMENT, sort=False)):
    alphas = np.linspace(0.5, 1.0, len(rows))
    outer_colors.extend(to_rgba(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], alpha) for alpha in alphas)

# Square canvas for symmetric circular shapes: figsize=(6, 6) x dpi=400 -> 2400x2400 px
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Inner ring (departments)
inner_wedge_props = {"width": 0.4, "edgecolor": PAGE_BG, "linewidth": 2}
wedges_inner, _ = ax.pie(
    dept_totals,
    radius=0.6,
    colors=[IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(departments))],
    wedgeprops=inner_wedge_props,
    startangle=90,
)

# Outer ring (categories within departments)
outer_wedge_props = {"width": 0.35, "edgecolor": PAGE_BG, "linewidth": 1.5}
wedges_outer, _ = ax.pie(df[BUDGET], radius=1.0, colors=outer_colors, wedgeprops=outer_wedge_props, startangle=90)

# A thin halo behind wedge labels keeps them crisp against every segment shade
halo = [pe.withStroke(linewidth=3, foreground=PAGE_BG)]

# Department labels (inner ring) - bold, the largest data-label tier
for wedge, dept, dept_total in zip(wedges_inner, departments, dept_totals, strict=True):
    angle = np.radians((wedge.theta2 + wedge.theta1) / 2)
    ax.text(
        0.4 * np.cos(angle),
        0.4 * np.sin(angle),
        f"{dept}\n${dept_total}K",
        ha="center",
        va="center",
        fontsize=10,
        fontweight="bold",
        color=INK,
        path_effects=halo,
    )

# Category labels (outer ring) - regular weight, larger segments only
for wedge, (_, row) in zip(wedges_outer, df.iterrows(), strict=True):
    if row[BUDGET] >= LABEL_MIN_SHARE * total:
        angle = np.radians((wedge.theta2 + wedge.theta1) / 2)
        ax.text(
            0.825 * np.cos(angle),
            0.825 * np.sin(angle),
            f"{row[CATEGORY]}\n${row[BUDGET]}K",
            ha="center",
            va="center",
            fontsize=8,
            color=INK,
            path_effects=halo,
        )

# Legend: every department + category pair, each swatch in its slice's own color.
# Handles are ordered so that each row of the 3-column legend is one department.
n_cat = len(df) // len(departments)
order = [d * n_cat + c for c in range(n_cat) for d in range(len(departments))]
legend_elements = [
    plt.Rectangle(
        (0, 0),
        1,
        1,
        facecolor=outer_colors[k],
        edgecolor=INK_SOFT,
        linewidth=0.5,
        label=f"{df[DEPARTMENT].iloc[k]}: {df[CATEGORY].iloc[k]}",
    )
    for k in order
]
leg = fig.legend(
    handles=legend_elements,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.02),
    ncol=n_cat,
    fontsize=8,
    frameon=True,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
    handlelength=1.2,
    handletextpad=0.6,
    columnspacing=1.6,
)
leg.get_frame().set_linewidth(0.5)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.suptitle(
    "donut-nested · python · matplotlib · anyplot.ai", x=0.5, y=0.97, fontsize=12, fontweight="medium", color=INK
)

ax.set_aspect("equal")
ax.set_xlim(-1.02, 1.02)
ax.set_ylim(-1.02, 1.02)
# Fixed margins instead of bbox_inches="tight" (which drifts the canvas size); the legend sits below the donut.
fig.subplots_adjust(left=0.03, right=0.97, top=0.94, bottom=0.2)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
