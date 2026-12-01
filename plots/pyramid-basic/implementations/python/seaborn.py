""" anyplot.ai
pyramid-basic: Basic Pyramid Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73.
# The two sides carry no widely-shared color expectation, so: left → brand green, right → lavender.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
AGE_GROUP = "Age Group"  # role: category
MALE = "Male"  # role: value_left
FEMALE = "Female"  # role: value_right
GENDER = "Gender"  # role: extra
POPULATION = "Population (thousands)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("population.csv")
# One row per category, categories in ascending order (drawn bottom to top); one column per side.
df = pd.DataFrame(
    {
        AGE_GROUP: ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80+"],
        MALE: [4200, 4500, 5100, 5400, 4800, 4200, 3500, 2200, 1100],
        FEMALE: [4000, 4300, 4900, 5200, 4700, 4400, 3800, 2800, 1700],
    }
)

# Plot
sides = [MALE, FEMALE]
plot_df = df.melt(id_vars=AGE_GROUP, value_vars=sides, var_name=GENDER, value_name=POPULATION)
plot_df["signed"] = plot_df[POPULATION].where(plot_df[GENDER] != MALE, -plot_df[POPULATION])
limit = plot_df[POPULATION].max() * 1.1

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

sns.barplot(
    data=plot_df,
    y=AGE_GROUP,
    x="signed",
    hue=GENDER,
    hue_order=sides,
    palette=IMPRINT_PALETTE[: len(sides)],
    ax=ax,
    dodge=False,
    orient="h",
    width=0.8,
    edgecolor=PAGE_BG,
    linewidth=0.6,
)

ax.set_xlabel(POPULATION, fontsize=11)
ax.set_ylabel(AGE_GROUP, fontsize=11)
ax.set_title("pyramid-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.tick_params(axis="both", labelsize=9)

# One symmetric scale; tick labels show magnitudes on both sides
ax.set_xlim(-limit, limit)
# Categorical y puts the first row on top; flip so ages ascend from bottom to top
ax.invert_yaxis()
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{abs(v):,.0f}"))

# Central axis and x-only grid
ax.axvline(x=0, color=INK, linewidth=1.0, alpha=0.6)
ax.grid(True, axis="x", alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)

sns.despine(ax=ax, top=True, right=True)

legend = ax.legend(title=GENDER, fontsize=9, title_fontsize=10, loc="upper right")
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
