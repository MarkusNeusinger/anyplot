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

# Imprint palette (8 hues, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines colored by t), with its stops for this theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants: semantic start (go) / end (stop) marker colors, Imprint positions 1 and 5
COLOR_START = IMPRINT_PALETTE[0]
COLOR_END = IMPRINT_PALETTE[4]

# Column constants
CURVE = "Curve"  # role: extra
T = "Parameter t (rad)"  # role: t
X = "x"  # role: x
Y = "y"  # role: y
X_FORMULA = "x formula"  # role: extra
Y_FORMULA = "y formula"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
curves = [
    ("Lissajous Figure", 2 * np.pi, "x(t) = sin(3t)", "y(t) = sin(2t)", lambda t: (np.sin(3 * t), np.sin(2 * t))),
    (
        "Archimedean Spiral",
        4 * np.pi,
        "x(t) = t · cos(t)",
        "y(t) = t · sin(t)",
        lambda t: (t * np.cos(t), t * np.sin(t)),
    ),
]
frames = []
for name, t_max, x_formula, y_formula, curve in curves:
    t = np.linspace(0, t_max, 1000)
    x, y = curve(t)
    frames.append(pd.DataFrame({CURVE: name, T: t, X: x, Y: y, X_FORMULA: x_formula, Y_FORMULA: y_formula}))
df = pd.concat(frames, ignore_index=True)

# Plot
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, layout="constrained")
fig.get_layout_engine().set(w_pad=0.04, h_pad=0.04)
axes = fig.subplots(1, df[CURVE].nunique())
legend_entries = {}
for ax, (name, rows) in zip(np.atleast_1d(axes), df.groupby(CURVE, sort=False), strict=True):
    ax.set_facecolor(PAGE_BG)
    xy = rows[[X, Y]].to_numpy()
    segments = np.stack([xy[:-1], xy[1:]], axis=1)
    lc = LineCollection(segments, cmap=imprint_seq, linewidth=2.5, capstyle="round")
    lc.set_array(rows[T].to_numpy()[:-1])
    ax.add_collection(lc)
    ax.autoscale()
    ax.margins(0.08)

    # Start and end markers on the true first and last points
    t_start, t_end = rows[T].iloc[0], rows[T].iloc[-1]
    for marker, color, point, t_value, role in (
        ("o", COLOR_START, xy[0], t_start, "Start"),
        ("s", COLOR_END, xy[-1], t_end, "End"),
    ):
        t_text = "0" if t_value == 0 else f"{t_value / np.pi:g}π"
        (handle,) = ax.plot(
            point[0],
            point[1],
            marker,
            color=color,
            markersize=7,
            zorder=5,
            markeredgecolor=PAGE_BG,
            markeredgewidth=1.0,
        )
        legend_entries.setdefault(f"{role} (t = {t_text})", handle)

    cb = fig.colorbar(lc, ax=ax, pad=0.03, aspect=30, shrink=0.8)
    cb.set_label(T, fontsize=10, labelpad=6, color=INK_SOFT)
    cb.ax.tick_params(labelsize=8, colors=INK_SOFT)
    cb.outline.set_visible(False)

    # Callout: the self-crossing nearest the origin for a closed curve, the mid-growth turn for an open one
    closed = np.allclose(xy[0], xy[-1], atol=1e-6)
    target = int(np.argmin(np.hypot(*xy.T[:, 100:-100]))) + 100 if closed else int(len(xy) * 0.75)
    note = "Self-intersection\nat origin (3:2 ratio)" if closed else "Radius grows\nlinearly with t"
    ax.annotate(
        note,
        xy=xy[target],
        xytext=(0.5, -0.3) if closed else (0.1, 0.93),
        textcoords="axes fraction",
        fontsize=8,
        color=INK_MUTED,
        fontstyle="italic",
        ha="center",
        arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 0.8, "shrinkB": 3},
    )

    ax.set_aspect("equal")
    ax.set_xlabel(rows[X_FORMULA].iloc[0], fontsize=10, color=INK)
    ax.set_ylabel(rows[Y_FORMULA].iloc[0], fontsize=10, color=INK)
    ax.set_title(name, fontsize=12, fontweight="medium", pad=8, color=INK)
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)

# One legend below both panels, clear of the curves
leg = fig.legend(
    list(legend_entries.values()),
    list(legend_entries.keys()),
    loc="outside lower center",
    ncol=len(legend_entries),
    fontsize=8,
    frameon=True,
    fancybox=False,
    framealpha=0.9,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.suptitle("line-parametric · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
