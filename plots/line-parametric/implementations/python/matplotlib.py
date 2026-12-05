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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks stops): the parameter t colors lines drawn on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Semantic marker colors: green = start (go), red = end (stop)
COLOR_START = IMPRINT_PALETTE[0]
COLOR_END = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
T = "Parameter t (rad)"  # role: t
X = "x"  # role: x
Y = "y"  # role: y
X_FORMULA = "x formula"  # role: extra
Y_FORMULA = "y formula"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
t_lissajous = np.linspace(0, 2 * np.pi, 1000)
t_spiral = np.linspace(0, 4 * np.pi, 1000)
df = pd.DataFrame(
    {
        CURVE: ["Lissajous Figure"] * 1000 + ["Archimedean Spiral"] * 1000,
        T: np.concatenate([t_lissajous, t_spiral]),
        X: np.concatenate([np.sin(3 * t_lissajous), t_spiral * np.cos(t_spiral)]),
        Y: np.concatenate([np.sin(2 * t_lissajous), t_spiral * np.sin(t_spiral)]),
        X_FORMULA: ["x(t) = sin(3t)"] * 1000 + ["x(t) = t · cos(t)"] * 1000,
        Y_FORMULA: ["y(t) = sin(2t)"] * 1000 + ["y(t) = t · sin(t)"] * 1000,
    }
)

# Plot: reads only df and the constants above
curves = list(df.groupby(CURVE, sort=False))
fig, axes = plt.subplots(1, len(curves), figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, layout="constrained")
for ax, (name, rows) in zip(np.atleast_1d(axes), curves, strict=True):
    ax.set_facecolor(PAGE_BG)
    t, x, y = rows[T].to_numpy(), rows[X].to_numpy(), rows[Y].to_numpy()
    points = np.column_stack([x, y]).reshape(-1, 1, 2)
    lc = LineCollection(np.concatenate([points[:-1], points[1:]], axis=1), cmap=imprint_seq, linewidth=2.5)
    lc.set_array(t[:-1])
    ax.add_collection(lc)
    x_lo, x_hi, y_lo, y_hi = np.nanmin(x), np.nanmax(x), np.nanmin(y), np.nanmax(y)
    pad = 0.08 * max(x_hi - x_lo, y_hi - y_lo)
    ax.set_xlim(x_lo - pad, x_hi + pad)
    ax.set_ylim(y_lo - pad, y_hi + pad)
    ax.plot(
        x[0],
        y[0],
        "o",
        color=COLOR_START,
        markersize=8,
        zorder=5,
        label=f"Start (t = {t[0]:g})",
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
    )
    ax.plot(
        x[-1],
        y[-1],
        "s",
        color=COLOR_END,
        markersize=8,
        zorder=5,
        label=f"End (t = {t[-1] / np.pi:g}π)",
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
    )
    cb = fig.colorbar(lc, ax=ax, aspect=30, shrink=0.85, pad=0.03)
    cb.set_label(T, fontsize=10, color=INK_SOFT)
    cb.ax.tick_params(labelsize=8, colors=INK_SOFT)
    cb.outline.set_visible(False)

    ax.set_aspect("equal")
    ax.set_xlabel(rows[X_FORMULA].iloc[0], fontsize=10, color=INK)
    ax.set_ylabel(rows[Y_FORMULA].iloc[0], fontsize=10, color=INK)
    ax.set_title(name, fontsize=12, fontweight="medium", color=INK)
    ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)

# One shared legend below the panels, entries deduplicated by label
handles = {}
for ax in np.atleast_1d(axes):
    for handle, label in zip(*ax.get_legend_handles_labels(), strict=True):
        handles.setdefault(label, handle)
leg = fig.legend(
    list(handles.values()),
    list(handles),
    loc="outside lower center",
    ncol=len(handles),
    fontsize=9,
    frameon=True,
    fancybox=False,
    framealpha=0.9,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.suptitle("line-parametric · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
