"""anyplot.ai
donut-basic: Basic Donut Chart
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os

import matplotlib.pyplot as plt
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {DEPARTMENT: ["Engineering", "Marketing", "Operations", "Sales", "Support"], BUDGET: [480, 210, 155, 125, 55]}
)

# Plot: reads only df and the constants above
total = df[BUDGET].sum()

# Square canvas for symmetric circular shapes: figsize=(6, 6) × dpi=400 → 2400×2400 px
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

wedges, _, autotexts = ax.pie(
    df[BUDGET],
    autopct="%1.1f%%",
    startangle=90,
    colors=IMPRINT_PALETTE,
    wedgeprops={"width": 0.42, "edgecolor": PAGE_BG, "linewidth": 2},
    pctdistance=0.78,
)

# Percentage labels sit on colored wedges — off-white for contrast in both themes
for autotext in autotexts:
    autotext.set_fontsize(9)
    autotext.set_color("#F0EFE8")
    autotext.set_fontweight("bold")

# Center metric: subtitle, thin rule, bold total (axes fractions, the ring centre is the axes centre)
ax.text(0.5, 0.548, "Total budget", ha="center", va="center", fontsize=8, color=INK_SOFT, transform=ax.transAxes)
ax.plot([0.43, 0.57], [0.512, 0.512], color=INK_SOFT, linewidth=0.5, alpha=0.6, transform=ax.transAxes)
ax.text(
    0.5,
    0.46,
    f"${total:,}K",
    ha="center",
    va="center",
    fontsize=22,
    fontweight="bold",
    color=INK,
    transform=ax.transAxes,
)

ax.set_aspect("equal")

title = "Budget by Department · donut-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=14)

# Value-enriched legend: category names with absolute budget amounts
legend_labels = [f"{cat}  ·  ${val:,}K" for cat, val in zip(df[DEPARTMENT], df[BUDGET], strict=True)]
leg = ax.legend(
    wedges,
    legend_labels,
    loc="lower center",
    bbox_to_anchor=(0.5, -0.14),
    ncol=3,
    fontsize=8,
    frameon=True,
    handlelength=1.0,
    handleheight=0.85,
    handletextpad=0.5,
    columnspacing=1.2,
    borderpad=0.6,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.5)
for text in leg.get_texts():
    text.set_color(INK_SOFT)

fig.subplots_adjust(left=0.05, right=0.95, top=0.9, bottom=0.2)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
