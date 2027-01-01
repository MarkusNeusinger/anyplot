""" anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Columns: set these to your table's column names
TASK = "Task"  # role: group
COMPLETION_TIME = "Completion Time (ms)"  # role: value

# Data: UI task completion times, ordered by rising interaction complexity.
# Replace this block with your own table, for example df = pd.read_csv("completion_times.csv")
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
gamma_shape = 6  # moderate right skew, characteristic of human completion-time distributions
df = pd.DataFrame(
    {
        TASK: np.repeat(tasks, 180),
        COMPLETION_TIME: np.concatenate(
            [np.random.gamma(shape=gamma_shape, scale=mu / gamma_shape, size=180) for mu in mean_ms]
        ),
    }
)

# Plot: reads only df and the constants above
# Imprint sequential ramp (marks stops): single-polarity, tracks rising task complexity
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
groups = list(df[TASK].unique())
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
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

# Solid ridges with a thin page-colored outline; the baseline is drawn after its own ridge
# (above its outline) and before the next ridge in front, which covers it where it rises past
g.map(
    sns.kdeplot,
    COMPLETION_TIME,
    bw_adjust=0.8,
    cut=0,
    clip_on=False,
    fill=True,
    alpha=1,
    edgecolor=PAGE_BG,
    linewidth=1.2,
)
g.map(plt.axhline, y=0, linewidth=1, linestyle="-", color=INK_SOFT, clip_on=False, zorder=5)


def label(x, color, label):
    ax = plt.gca()
    ax.text(
        -0.02, 0, label, fontsize=12, fontweight="bold", color=color, ha="right", va="center", transform=ax.transAxes
    )


g.map(label, COMPLETION_TIME)

# Overlap and cleanup
g.figure.subplots_adjust(hspace=-0.66, left=0.26, right=0.97, top=0.93, bottom=0.12)
g.set_titles("")
g.set(yticks=[], ylabel="", ylim=(0, None), xlim=(0, df[COMPLETION_TIME].max() * 1.05))
g.despine(bottom=True, left=True)

g.axes[-1, 0].set_xlabel(COMPLETION_TIME, fontsize=11, color=INK)
g.axes[-1, 0].tick_params(axis="x", labelsize=9, colors=INK_SOFT)

g.figure.set_size_inches(8, 4.5)
g.figure.patch.set_facecolor(PAGE_BG)
g.figure.suptitle("ridgeline-basic · python · seaborn · anyplot.ai", fontsize=13, y=0.98, fontweight="bold", color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
