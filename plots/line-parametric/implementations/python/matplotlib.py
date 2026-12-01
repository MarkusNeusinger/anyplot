"""anyplot.ai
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

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Semantic marker colors: green = start (go), red = end (stop) — Imprint positions 1 and 5
COLOR_START = IMPRINT_PALETTE[0]
COLOR_END = IMPRINT_PALETTE[4]

# Constants
CROSSING_GAP = 50  # samples apart along t for two points to count as a crossing, not neighbours
CROSSING_TOL = 0.01  # a crossing is two such points closer than this share of the curve's size

# Columns: set these to your table's column names
CURVE = "Curve"  # which curve a row belongs to
T = "Parameter t (rad)"  # role: t
X = "x(t)"  # role: x
Y = "y(t)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
t_lissajous = np.linspace(0, 2 * np.pi, 1000)
t_spiral = np.linspace(0, 4 * np.pi, 1000)
df = pd.concat(
    [
        pd.DataFrame(
            {CURVE: "Lissajous figure", T: t_lissajous, X: np.sin(3 * t_lissajous), Y: np.sin(2 * t_lissajous)}
        ),
        pd.DataFrame(
            {CURVE: "Archimedean spiral", T: t_spiral, X: t_spiral * np.cos(t_spiral), Y: t_spiral * np.sin(t_spiral)}
        ),
    ],
    ignore_index=True,
)

# Plot
curves = list(df.groupby(CURVE, sort=False))
fig, axes = plt.subplots(1, len(curves), figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, squeeze=False)

for ax, (name, rows) in zip(axes[0], curves, strict=True):
    ax.set_facecolor(PAGE_BG)
    t, x, y = rows[T].to_numpy(), rows[X].to_numpy(), rows[Y].to_numpy()

    # One line colored per segment by t, so the gradient runs in the direction of traversal
    points = np.column_stack([x, y]).reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    lc = LineCollection(segments, cmap=imprint_seq, linewidth=2.5, capstyle="round")
    lc.set_array(t[:-1])
    lc.set_clim(t.min(), t.max())
    ax.add_collection(lc)

    ax.plot(
        x[0],
        y[0],
        "o",
        color=COLOR_START,
        markersize=7,
        zorder=5,
        label="Start (t = t_min)",
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
    )
    ax.plot(
        x[-1],
        y[-1],
        "s",
        color=COLOR_END,
        markersize=7,
        zorder=5,
        label="End (t = t_max)",
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
    )

    cb = fig.colorbar(lc, ax=ax, pad=0.03, aspect=30, shrink=0.85)
    cb.set_label(T, fontsize=10, labelpad=6, color=INK_SOFT)
    cb.ax.tick_params(labelsize=9, colors=INK_SOFT)
    cb.outline.set_visible(False)

    # Callouts come from rules over the rows, drawn only when the rows meet them
    span = max(np.ptp(x), np.ptp(y))
    gap = np.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
    gap[np.abs(np.arange(len(t))[:, None] - np.arange(len(t))[None, :]) < CROSSING_GAP] = np.inf
    i_cross = np.unravel_index(np.argmin(gap), gap.shape)[0]
    radius = np.hypot(x, y)
    if gap.min() < CROSSING_TOL * span:
        ax.annotate(
            "Curve crosses itself",
            xy=(x[i_cross], y[i_cross]),
            xytext=(45, -60),
            textcoords="offset points",
            fontsize=9,
            color=INK_MUTED,
            fontstyle="italic",
            arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 0.8},
            ha="center",
            bbox={"facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9, "pad": 2},
        )
    elif np.corrcoef(t, radius)[0, 1] > 0.99:
        i_mid = np.argmin(np.abs(t - 0.5 * t.max()))
        ax.annotate(
            "Radius grows\nlinearly with t",
            xy=(x[i_mid], y[i_mid]),
            xytext=(50, 50),
            textcoords="offset points",
            fontsize=9,
            color=INK_MUTED,
            fontstyle="italic",
            arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 0.8},
            ha="right",
            bbox={"facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9, "pad": 2},
        )

    ax.margins(0.08)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.set_xlabel(X, fontsize=10, color=INK)
    ax.set_ylabel(Y, fontsize=10, color=INK)
    ax.set_title(name, fontsize=12, fontweight="medium", pad=8, color=INK)
    ax.tick_params(axis="both", labelsize=9, colors=INK_SOFT)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)

# One shared legend for the start and end markers
leg = fig.legend(
    *axes[0][0].get_legend_handles_labels(), loc="lower center", ncol=2, fontsize=9, frameon=True, fancybox=False
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Figure title
title = "line-parametric · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=12, fontweight="medium", y=0.98, color=INK)

plt.tight_layout(rect=[0, 0.07, 1, 0.94])
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
