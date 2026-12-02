""" anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "Task"  # role: group
REACTION_TIME = "Reaction Time (ms)"  # role: value

# Data: UI task reaction times, ordered by rising interaction complexity.
# Replace this block with your own table, for example df = pd.read_csv("reaction_times.csv")
np.random.seed(42)
tasks = [
    "Single Tap",
    "Double Tap",
    "Swipe Gesture",
    "Tap & Hold",
    "Drag & Drop",
    "Dropdown Select",
    "Text Entry",
    "Menu Navigation",
    "Multi-Step Form",
]
mean_ms = [280, 350, 420, 480, 560, 630, 720, 810, 950]
gamma_shape = 6  # moderate right skew, characteristic of human reaction-time distributions
df = pd.DataFrame(
    {
        TASK: np.repeat(tasks, 180),
        REACTION_TIME: np.concatenate(
            [np.random.gamma(shape=gamma_shape, scale=mu / gamma_shape, size=180) for mu in mean_ms]
        ),
    }
)

# Plot: reads only df and the constants above
# Imprint sequential gradient (brand green -> blue): single-polarity, tracks rising task complexity
groups = list(df[TASK].unique())
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", [IMPRINT_PALETTE[0], IMPRINT_PALETTE[2]])
palette = [imprint_seq(t) for t in np.linspace(0, 1, len(groups))]

# Configure seaborn: transparent axes so figure background shows through
sns.set_theme(
    style="white",
    rc={
        "axes.facecolor": (0, 0, 0, 0),
        "figure.facecolor": PAGE_BG,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
    },
)

# FacetGrid ridgeline layout (simplest task at top -> most complex task at bottom)
g = sns.FacetGrid(df, row=TASK, hue=TASK, aspect=15, height=0.6, palette=palette, row_order=groups, hue_order=groups)

# Filled density curves
g.map(sns.kdeplot, REACTION_TIME, bw_adjust=0.8, clip_on=False, fill=True, alpha=0.85, linewidth=2.5)

# Outline in ELEVATED_BG creates visible separation between overlapping ridges on both themes
g.map(sns.kdeplot, REACTION_TIME, bw_adjust=0.8, clip_on=False, color=ELEVATED_BG, linewidth=3)

# Baseline
g.map(plt.axhline, y=0, linewidth=2, linestyle="-", color=INK_SOFT, clip_on=False)


def label(x, color, label):
    ax = plt.gca()
    ax.text(
        -0.02, 0.38, label, fontsize=12, fontweight="bold", color=color, ha="right", va="center", transform=ax.transAxes
    )
    ax.text(
        -0.02,
        0.06,
        f"μ ≈ {x.mean():.0f} ms",
        fontsize=10,
        color=INK_SOFT,
        ha="right",
        va="center",
        transform=ax.transAxes,
    )


g.map(label, REACTION_TIME)

# Overlap and cleanup
g.figure.subplots_adjust(hspace=-0.5)
g.set_titles("")
g.set(yticks=[], ylabel="")
g.despine(bottom=True, left=True)

g.axes[-1, 0].set_xlabel(REACTION_TIME, fontsize=11, color=INK)
g.axes[-1, 0].tick_params(axis="x", labelsize=9, colors=INK_SOFT)

g.figure.set_size_inches(8, 4.5)
g.figure.patch.set_facecolor(PAGE_BG)
g.figure.suptitle("ridgeline-basic · python · seaborn · anyplot.ai", fontsize=13, y=0.98, fontweight="bold", color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
