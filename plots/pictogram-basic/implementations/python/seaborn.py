""" anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-11-30
"""

import os
import sys


# Remove this file's directory from sys.path so "import seaborn" resolves to the library
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p != _this_dir]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.path import Path


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
UNIT = 10  # one icon stands for this many units
ICON_SIZE = 26  # icon diameter in points


def cut_circle(fraction):
    """Marker path: the left `fraction` of a unit circle, cut by a vertical chord."""
    cut = -1 + 2 * fraction
    theta = np.linspace(np.arccos(np.clip(cut, -1, 1)), 2 * np.pi - np.arccos(np.clip(cut, -1, 1)), 60)
    verts = np.column_stack([np.cos(theta), np.sin(theta)])
    return Path(np.vstack([verts, verts[:1]]), closed=True)


# Columns: set these to your table's column names
CATEGORY = "Language"  # role: category
VALUE = "Respondents using it (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame({CATEGORY: ["Python", "JavaScript", "Java", "C++", "Go"], VALUE: [67, 55, 43, 32, 25]})

# Plot: reads only df and the constants above
categories = df[CATEGORY].tolist()
full_counts = (df[VALUE] // UNIT).astype(int)
fractions = (df[VALUE] % UNIT) / UNIT
icons = pd.DataFrame(
    {CATEGORY: np.repeat(categories, full_counts), "position": np.concatenate([np.arange(n) for n in full_counts])}
)

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Full icons: one stripplot dot per unit, without jitter, so each row is a regular line of icons
sns.stripplot(
    data=icons,
    x="position",
    y=CATEGORY,
    order=categories,
    color=IMPRINT_PALETTE[0],
    size=ICON_SIZE,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    jitter=False,
    legend=False,
    zorder=3,
    ax=ax,
)

# Partial icons: one cut circle at the end of the row, filled in proportion to the remainder
for row, (count, fraction) in enumerate(zip(full_counts, fractions, strict=True)):
    if fraction > 0:
        ax.scatter(
            [count],
            [row],
            marker=cut_circle(fraction),
            s=ICON_SIZE**2 * 1.05,
            color=IMPRINT_PALETTE[0],
            edgecolor=PAGE_BG,
            linewidth=0.8,
            zorder=3,
        )

# Value labels to the right of each row
for row, (value, count, fraction) in enumerate(zip(df[VALUE], full_counts, fractions, strict=True)):
    ax.text(count - (fraction == 0) + 0.7, row, f"{value}%", fontsize=9, va="center", ha="left", color=INK)

# Legend: one icon of the rows and its unit value
unit_icon = Line2D(
    [], [], marker="o", linestyle="", color=IMPRINT_PALETTE[0], markersize=ICON_SIZE * 0.6, markeredgecolor=PAGE_BG
)
ax.legend([unit_icon], [f"= {UNIT}% of respondents"], loc="lower right", fontsize=9, frameon=True, borderpad=0.8)

# Style
ax.set_xlim(-0.7, full_counts.max() + 2.0)
ax.set_ylim(len(categories) - 0.4, -0.6)
ax.set_xlabel("")
ax.set_ylabel("")
ax.tick_params(axis="y", length=0, pad=8, labelsize=10)
ax.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
ax.set_title("pictogram-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=14, color=INK)
sns.despine(left=True, bottom=True, ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
