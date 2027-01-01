"""anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 carries the single series
BRAND = "#009E73"

# Constants
# Period-doubling points of the logistic map: (label, r, side of its line for the label)
BIFURCATIONS = [("Period-2", 3.0, "left"), ("Period-4", 3.449, "left"), ("Period-8", 3.544, "right")]
REFERENCE_ROWS = 400_000  # table size that the 4 px, 30 % opacity points are tuned for
POINT_PX = 4  # point width in the 3200 px picture
POINT_ALPHA = 0.30
DPI = 400

# Columns: set these to your table's column names
PARAMETER = "Growth Rate (r)"  # role: parameter
STATE = "Steady-State Population (x)"  # role: state

# Data: logistic map x(n+1) = r * x(n) * (1 - x(n)); replace with your own table,
# for example df = pd.read_csv("orbits.csv")
r_min, r_max = 2.5, 4.0
num_r = 2000
discarded = 3000
states_per_r = 200

r_values = np.linspace(r_min, r_max, num_r)
x = np.full(num_r, 0.5)
for _ in range(discarded):
    x = r_values * x * (1 - x)
states = np.empty((states_per_r, num_r))
for j in range(states_per_r):
    x = r_values * x * (1 - x)
    states[j] = x
df = pd.DataFrame({PARAMETER: np.tile(r_values, states_per_r), STATE: states.ravel()})

# Plot
# A table with fewer rows gets larger, stronger points so the structure stays visible
boost = max(1.0, (REFERENCE_ROWS / len(df)) ** 0.5)
point_pt = POINT_PX * boost * 72 / DPI
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=DPI, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.scatter(
    df[PARAMETER],
    df[STATE],
    s=point_pt**2,
    color=BRAND,
    alpha=min(1.0, POINT_ALPHA * boost),
    linewidths=0,
    rasterized=True,
    zorder=1,
)

# Bifurcation points: thin dashed lines, one row of labels below all branches
for label, r_bif, side in BIFURCATIONS:
    ax.axvline(r_bif, color=INK_SOFT, linewidth=0.7, linestyle="--", alpha=0.6, zorder=2)
    ax.annotate(
        f"{label}  r ≈ {r_bif}",
        xy=(r_bif, 0.03),
        xycoords=("data", "axes fraction"),
        xytext=(-4 if side == "left" else 4, 0),
        textcoords="offset points",
        fontsize=9,
        color=INK,
        ha="right" if side == "left" else "left",
        va="bottom",
        zorder=4,
    )

# Style
ax.set_xlabel(PARAMETER, fontsize=10, color=INK)
ax.set_ylabel(STATE, fontsize=10, color=INK)
title = "bifurcation-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_xlim(df[PARAMETER].min(), df[PARAMETER].max())
ax.set_ylim(0, 1)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

fig.subplots_adjust(left=0.07, right=0.97, top=0.92, bottom=0.10)
plt.savefig(f"plot-{THEME}.png", dpi=DPI, facecolor=PAGE_BG)
