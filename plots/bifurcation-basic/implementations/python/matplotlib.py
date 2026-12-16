"""anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, PowerNorm


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (continuous density below uses the Imprint sequential ramp)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks: the density cells are colored marks on the page.
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
imprint_seq.set_bad(PAGE_BG)  # empty bins show the page

# Constants: period-doubling points of the logistic map
PERIOD_DOUBLINGS = [(3.0, "Period-2"), (3.449, "Period-4"), (3.544, "Period-8")]

# Columns
PARAMETER = "Growth rate (r)"  # role: parameter
STATE = "Steady-state population (x)"  # role: state

# Data: logistic map x(n+1) = r * x(n) * (1 - x(n)); replace with your own table,
# for example df = pd.read_csv("orbits.csv")
r_values = np.linspace(2.5, 4.0, 2000)
x = np.full_like(r_values, 0.5)
for _ in range(200):  # discard transients
    x = r_values * x * (1 - x)
recorded = []
for _ in range(100):  # record the settled orbit
    x = r_values * x * (1 - x)
    recorded.append(x)
df = pd.DataFrame({PARAMETER: np.tile(r_values, 100), STATE: np.concatenate(recorded)})

# Plot
r_min, r_max = df[PARAMETER].min(), df[PARAMETER].max()
hist, r_edges, x_edges = np.histogram2d(df[PARAMETER], df[STATE], bins=[800, 600], range=[[r_min, r_max], [0, 1]])
hist = np.ma.masked_where(hist == 0, hist)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Density rendering; PowerNorm lifts the sparse branches so thin lines stay visible
ax.pcolormesh(
    r_edges,
    x_edges,
    hist.T,
    cmap=imprint_seq,
    norm=PowerNorm(gamma=0.40, vmin=1, vmax=hist.max()),
    rasterized=True,
    zorder=1,
)

# Period-doubling points: thin marker line plus a label that ends at its line
label_bbox = {"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9}
shown = [(r, name) for r, name in PERIOD_DOUBLINGS if r_min < r < r_max]
for k, (r_bif, name) in enumerate(shown):
    ax.axvline(r_bif, color=INK_SOFT, linewidth=0.7, linestyle="--", alpha=0.6, zorder=2)
    ax.annotate(
        f"{name}  r ≈ {r_bif}",
        xy=(r_bif, 0.97 - 0.10 * k),
        xycoords=("data", "axes fraction"),
        xytext=(-4, 0),
        textcoords="offset points",
        fontsize=10,
        color=INK,
        ha="right",
        va="top",
        bbox=label_bbox,
        zorder=4,
    )

# Style
title = "bifurcation-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(PARAMETER, fontsize=10, color=INK)
ax.set_ylabel(STATE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_xlim(r_min, r_max)
ax.set_ylim(0, 1)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

fig.subplots_adjust(left=0.07, right=0.97, top=0.92, bottom=0.10)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
