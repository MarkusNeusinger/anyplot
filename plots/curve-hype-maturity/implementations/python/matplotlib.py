""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.transforms import blended_transform_factory


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp, marks stops: the ordered year classes take four even steps of it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
CLASS_MARKERS = ["o", "s", "^", "D", "v", "P", "X", "p"]
PHASE_NAMES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.17, 0.37, 0.60, 0.81]  # limits between the five phases on the 0-1 time axis
STEEP = 0.4  # slope in axes units above which a label moves to the open side of a flank
CREST = -30  # bend in axes units below which a point sits on the crest and its label goes above
CHAR_WIDTH = 0.0078  # width of one label character as a share of the axes width


def hype(t):
    """Narrow bell for the peak on top of a slow logistic rise to the plateau."""
    return 0.08 + 0.80 * np.exp(-(((t - 0.26) / 0.075) ** 2)) + 0.46 / (1 + np.exp(-(t - 0.70) / 0.06))


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position along the curve"  # role: position
YEARS = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("sports_tech.csv")
df = pd.DataFrame(
    {
        TECHNOLOGY: [
            "Brain-stimulation headsets",
            "Smart mouthguards",
            "AI referee assistants",
            "VR training simulators",
            "Sweat biomarker patches",
            "Smart-ring sleep scores",
            "Connected rowing machines",
            "Markerless motion capture",
            "Interactive climbing walls",
            "Running power meters",
            "Automated line calling",
            "Heart-rate chest straps",
        ],
        POSITION: [0.04, 0.10, 0.145, 0.21, 0.265, 0.32, 0.42, 0.50, 0.56, 0.67, 0.76, 0.90],
        YEARS: [
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "5 to 10 years",
            "Over 10 years",
            "2 to 5 years",
            "2 to 5 years",
            "2 to 5 years",
            "5 to 10 years",
            "2 to 5 years",
            "Under 2 years",
            "Under 2 years",
        ],
    }
)

# Plot: reads only df and the constants above
t = np.linspace(0, 1, 600)
curve = hype(t)
span = curve.max() - curve.min()
y_bottom = curve.min() - 0.32 * span
y_top = curve.max() + 0.2 * span
heights = hype(df[POSITION].to_numpy(dtype=float))

# Slope and bend of the curve at each technology, in axes units, decide where its label goes
aspect = 4.5 / 8
slope = np.gradient(curve, t) / (y_top - y_bottom) * aspect
bend = np.gradient(slope, t)
point_slope = np.interp(df[POSITION], t, slope)
point_bend = np.interp(df[POSITION], t, bend)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.06, right=0.98, top=0.90, bottom=0.14)

# Phase limits behind everything, then the curve
for limit in PHASE_LIMITS:
    ax.axvline(limit, color=INK_MUTED, linewidth=0.8, alpha=0.6, zorder=1)
ax.plot(t, curve, color=INK, linewidth=2.6, solid_capstyle="round", zorder=2)

# Markers: one color step and one shape per year class. The four classes keep their steps whatever
# the data holds; a table with other class names takes them in the order they appear.
present = list(df[YEARS].dropna().unique())
classes = YEAR_CLASSES if set(present) <= set(YEAR_CLASSES) else present
class_colors = {name: imprint_seq(i / max(len(classes) - 1, 1)) for i, name in enumerate(classes)}
class_markers = {name: CLASS_MARKERS[i % len(CLASS_MARKERS)] for i, name in enumerate(classes)}
for name, marker in class_markers.items():
    rows = df[POSITION][df[YEARS] == name].to_numpy(dtype=float)
    ax.scatter(
        rows, hype(rows), s=150, marker=marker, color=class_colors[name], edgecolors=PAGE_BG, linewidth=1.2, zorder=4
    )

# Labels: open side of a flank, above the crest, below the curve elsewhere, tied by a muted leader line.
# Labels below the curve share one row; a label that would touch its left neighbour slides right,
# and its leader leaves from its top-left corner, so it rises clear of that neighbour.
row_end = 0.0
for name, x, y, s, b in sorted(
    zip(df[TECHNOLOGY], df[POSITION], heights, point_slope, point_bend, strict=True),
    key=lambda row: np.inf if pd.isna(row[1]) else row[1],
):
    if pd.isna(name) or pd.isna(x):
        continue
    width = len(name) * CHAR_WIDTH
    if b < CREST:
        label_x, dy, ha, va, corner = x, 16, "center", "bottom", (0.5, 0)
    elif s > STEEP and x - 0.02 - width >= 0.005:
        label_x, dy, ha, va, corner = x - 0.02, 4, "right", "center", (1, 0.5)
    elif s > STEEP:
        # No room left of the flank before the axis: go below the curve, on the right
        label_x, dy, ha, va, corner = x + 0.02, -8, "left", "top", (0, 1)
    elif s < -STEEP and x + 0.02 + width <= 0.995:
        label_x, dy, ha, va, corner = x + 0.02, 4, "left", "center", (0, 0.5)
    elif s < -STEEP:
        label_x, dy, ha, va, corner = x - 0.02, -8, "right", "top", (1, 1)
    else:
        start = min(max(x - width / 2, row_end, 0.005), 0.995 - width)
        row_end = start + width + 0.015
        label_x, dy, ha, va = start, -20, "left", "top"
        corner = (min(max((x - start) / width, 0), 1), 1)
    ax.annotate(
        name,
        xy=(x, y),
        xytext=(label_x, dy),
        textcoords=("data", "offset points"),
        ha=ha,
        va=va,
        fontsize=7.5,
        color=INK,
        zorder=5,
        arrowprops={
            "arrowstyle": "-",
            "color": INK_MUTED,
            "linewidth": 0.6,
            "shrinkA": 1,
            "shrinkB": 5,
            "relpos": corner,
        },
    )

# Phase names in one row between the axis and the axis title, centered under each phase
edges = [0.0, *PHASE_LIMITS, 1.0]
below_axis = blended_transform_factory(ax.transData, ax.transAxes)
for phase, left, right in zip(PHASE_NAMES, edges[:-1], edges[1:], strict=True):
    ax.text(
        (left + right) / 2,
        -0.035,
        phase,
        transform=below_axis,
        ha="center",
        va="top",
        fontsize=9,
        color=INK_SOFT,
        fontweight="medium",
    )

ax.text(
    0.99,
    0.025,
    "Positions are illustrative assessments",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=7,
    style="italic",
    color=INK_MUTED,
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    zorder=3,
)

# Legend: all four classes in order, whatever the data holds
handles = [
    Line2D(
        [],
        [],
        marker=marker,
        linestyle="none",
        markersize=8,
        markerfacecolor=class_colors[name],
        markeredgecolor=PAGE_BG,
        label=name,
    )
    for name, marker in class_markers.items()
]
legend = ax.legend(handles=handles, title=YEARS, loc="upper right", fontsize=8, title_fontsize=8.5, frameon=True)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_frame().set_linewidth(0.6)
legend.get_title().set_color(INK)
plt.setp(legend.get_texts(), color=INK_SOFT)

# Style
title = "Hype Curve of Sports Technology · curve-hype-maturity · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)
ax.set_xlim(0, 1)
ax.set_ylim(y_bottom, y_top)
ax.set_xticks([])
ax.set_yticks([])
ax.set_xlabel("Time", fontsize=10, color=INK, labelpad=22)
ax.set_ylabel("Expectations", fontsize=10, color=INK, labelpad=8)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)
    ax.spines[side].set_linewidth(1.0)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
