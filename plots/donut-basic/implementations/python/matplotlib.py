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

# Imprint palette — 8 hues in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BUDGET = "Budget (USD thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {DEPARTMENT: ["Engineering", "Marketing", "Operations", "Sales", "Support"], BUDGET: [480, 210, 155, 125, 55]}
)

# Plot: reads only df and the constants above
total = df[BUDGET].sum()
colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(df))]

# Square canvas for symmetric circular shapes: figsize=(6, 6) × dpi=400 → 2400×2400 px
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

wedges, _, autotexts = ax.pie(
    df[BUDGET],
    autopct="%1.1f%%",
    startangle=90,
    counterclock=False,
    colors=colors,
    wedgeprops={"width": 0.42, "edgecolor": PAGE_BG, "linewidth": 2},
    pctdistance=0.79,
)

# Percentage labels: dark ink on light fills, off-white on dark fills
for autotext, color in zip(autotexts, colors, strict=False):
    red, green, blue = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    luminance = (0.299 * red + 0.587 * green + 0.114 * blue) / 255
    autotext.set_fontsize(9)
    autotext.set_color("#1A1A17" if luminance > 0.55 else "#FAF8F1")
    autotext.set_fontweight("bold")

# Center metric: subtitle, thin rule, bold total
ax.text(0, 0.12, "Total budget", ha="center", va="center", fontsize=8, color=INK_SOFT)
ax.plot([-0.18, 0.18], [0.03, 0.03], color=INK_SOFT, linewidth=0.5, alpha=0.6)
ax.text(0, -0.10, f"${total:,}K", ha="center", va="center", fontsize=22, fontweight="bold", color=INK)

ax.set_aspect("equal")

title = "Budget by Department · donut-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=10, fontweight="medium", color=INK, pad=14)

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
