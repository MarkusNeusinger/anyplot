""" anyplot.ai
line-parametric: Parametric Curve Plot
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os as _os
import sys as _sys


# Prevent this file (matplotlib.py) from shadowing the installed matplotlib package
_here = _os.path.dirname(_os.path.abspath(__file__))
_sys.path = [p for p in _sys.path if _os.path.abspath(p) != _here]
del _sys, _here

import math
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic exception: the start marker in green (go), the end marker in matte red (stop)
START_COLOR = IMPRINT_PALETTE[0]
END_COLOR = IMPRINT_PALETTE[4]

# Imprint sequential ramp, marks stops: the curves are lines on the page, colored by t
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)


# Constants
def t_text(t):
    """A parameter value as a whole multiple of π where it is one (0, π, 4π), else as a number."""
    k = round(t / np.pi)
    if not np.isclose(t, k * np.pi):
        return f"{t:.3g}"
    return {0: "0", 1: "π", -1: "−π"}.get(k, f"{k}π")


# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
T = "Parameter t (rad)"  # role: t
X = "Horizontal coordinate x(t)"  # role: x
Y = "Vertical coordinate y(t)"  # role: y

# Data: a Lissajous figure and an Archimedean spiral, one row per sample of t.
# Replace this block with your own table, for example df = pd.read_csv("curves.csv")
t_lissajous = np.linspace(0, 2 * np.pi, 1000)
t_spiral = np.linspace(0, 4 * np.pi, 1000)
df = pd.concat(
    [
        pd.DataFrame(
            {
                CURVE: "Lissajous figure\nx = sin 3t,  y = sin 2t",
                T: t_lissajous,
                X: np.sin(3 * t_lissajous),
                Y: np.sin(2 * t_lissajous),
            }
        ),
        pd.DataFrame(
            {
                CURVE: "Archimedean spiral\nx = t cos t,  y = t sin t",
                T: t_spiral,
                X: t_spiral * np.cos(t_spiral),
                Y: t_spiral * np.sin(t_spiral),
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
# One panel per curve, in a grid near the canvas's 16:9 shape
curves = list(df.groupby(CURVE, sort=False))
ncols = math.ceil(math.sqrt(len(curves) * 16 / 9))
nrows = math.ceil(len(curves) / ncols)
fig, axes = plt.subplots(
    nrows, ncols, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, squeeze=False, layout="constrained"
)
fig.get_layout_engine().set(w_pad=0.06, h_pad=0.06, wspace=0.04)

for ax, (name, rows) in zip(axes.flat, curves, strict=False):  # the grid can hold more cells than curves
    rows = rows.sort_values(T)
    t = rows[T].to_numpy(dtype=float, na_value=np.nan)
    points = rows[[X, Y]].to_numpy(dtype=float, na_value=np.nan).reshape(-1, 1, 2)

    # The curve in order of t, each segment colored by the t at its start
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    line = LineCollection(segments, cmap=imprint_seq, linewidth=2.5, capstyle="round")
    line.set_array(t[:-1])
    ax.add_collection(line)
    ax.margins(0.06)
    ax.autoscale_view()
    ax.set_aspect("equal")

    # Start and end on the curve's true first and last point; the start circle is drawn larger,
    # so it still rings the end square where a closed curve ends where it began
    timed = rows.dropna(subset=[T])
    start, end = timed.iloc[0], timed.iloc[-1]
    for row, marker, size, color, word in ((start, "o", 11, START_COLOR, "Start"), (end, "s", 7, END_COLOR, "End")):
        ax.plot(
            row[X],
            row[Y],
            marker,
            color=color,
            markersize=size,
            markeredgecolor=PAGE_BG,
            markeredgewidth=1.2,
            zorder=5,
            label=f"{word} (t = {t_text(row[T])})",
        )

    # The color bar spans exactly its panel's height, whatever the equal aspect leaves of the cell
    colorbar = fig.colorbar(line, cax=ax.inset_axes([1.05, 0.0, 0.035, 1.0]))
    colorbar.set_label(T, fontsize=10, labelpad=6, color=INK)
    colorbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
    colorbar.outline.set_visible(False)

    # Each panel's key sits under its own axes, clear of the curve; the pad (in font sizes) clears
    # the tick labels and the x title, whose heights are fixed in points, at any panel size
    legend = ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 0.0),
        borderaxespad=4.0,
        ncol=2,
        fontsize=8,
        frameon=False,
        handletextpad=0.4,
        columnspacing=1.4,
    )
    plt.setp(legend.get_texts(), color=INK_SOFT)

    ax.set_facecolor(PAGE_BG)
    ax.set_title(name, fontsize=11, fontweight="medium", color=INK, pad=8)
    ax.set_xlabel(X, fontsize=10, color=INK)
    ax.set_ylabel(Y, fontsize=10, color=INK)
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)

for ax in axes.flat[len(curves) :]:
    ax.set_visible(False)

fig.suptitle("line-parametric · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
