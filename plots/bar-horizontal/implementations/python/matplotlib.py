"""anyplot.ai
bar-horizontal: Horizontal Bar Chart
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"

# Columns: set these to your table's column names
LANGUAGE = "Programming language"  # role: category
POPULARITY = "Popularity (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("languages.csv")
df = pd.DataFrame(
    {
        LANGUAGE: ["Python", "JavaScript", "Java", "C++", "TypeScript", "C#", "Go", "Rust", "PHP", "Swift"],
        POPULARITY: [68.2, 62.5, 45.8, 42.1, 38.7, 33.5, 28.4, 25.1, 22.8, 18.3],
    }
)

# Plot: reads only df and the constants above
# Sort ascending so the top-ranked language sits at the top of the chart
table = df.sort_values(POPULARITY, kind="stable").reset_index(drop=True)
average = table[POPULARITY].mean()

# Highlight the leader in brand green, mute the rest to guide the eye
leader = table[POPULARITY].idxmax()
colors = [BRAND if i == leader else MUTED for i in table.index]

title = "bar-horizontal · python · matplotlib · anyplot.ai"
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bars = ax.barh(table.index, table[POPULARITY], height=0.65, color=colors, edgecolor="none")
ax.bar_label(bars, fmt="%.1f%%", padding=4, fontsize=8, color=INK)

# Average reference line for at-a-glance comparison
ax.axvline(average, color=INK_SOFT, linewidth=1, linestyle="--", alpha=0.6)
ax.annotate(
    f"avg {average:.1f}%",
    xy=(average, leader + 0.5),
    xytext=(5, 0),
    textcoords="offset points",
    fontsize=8,
    color=INK_SOFT,
    ha="left",
    va="center",
)

# Labels and styling
ax.set_xlabel(POPULARITY, fontsize=10, color=INK)
ax.set_ylabel(LANGUAGE, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_yticks(table.index, table[LANGUAGE])
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
ax.set_xlim(0, table[POPULARITY].max() * 1.14)

# Grid on x-axis only
ax.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Remove top and right spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
