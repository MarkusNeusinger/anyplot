"""anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order; one series uses the first
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "font.family": "sans-serif",
    },
)

# Constants: period-doubling points of the logistic map, (period, r), with the side
# of the marker line each label sits on so neighbouring labels never meet
BIFURCATIONS = [(2, 3.0, "left"), (4, 3.449, "right"), (8, 3.544, "left")]

# Columns: set these to your table's column names
GROWTH_RATE = "Growth Rate (r)"  # role: parameter
POPULATION = "Steady-State Population (x)"  # role: state

# Data: replace this block with your own table, for example df = pd.read_csv("orbits.csv")
# Logistic map x(n+1) = r * x(n) * (1 - x(n)); 300 transient steps are discarded per r
# and the next 200 states are kept.
r_values = np.linspace(2.5, 4.0, 5000)
transient = 300
n_keep = 200

x = np.full_like(r_values, 0.5)
for _ in range(transient):
    x = r_values * x * (1.0 - x)
kept = np.empty((n_keep, len(r_values)))
for step in range(n_keep):
    x = r_values * x * (1.0 - x)
    kept[step] = x

df = pd.DataFrame({GROWTH_RATE: np.tile(r_values, n_keep), POPULATION: kept.ravel()})

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.scatterplot(
    data=df,
    x=GROWTH_RATE,
    y=POPULATION,
    color=IMPRINT_PALETTE[0],
    s=0.5,
    alpha=0.15,
    linewidth=0,
    rasterized=True,
    ax=ax,
)

# Label each period doubling and tie it to its split with a thin dashed marker line
label_y = 1.06
for period, r_bif, ha in BIFURCATIONS:
    ax.axvline(r_bif, color=INK_MUTED, linewidth=0.8, linestyle="--", alpha=0.6)
    ax.text(r_bif, label_y, f"Period-{period}\nr ≈ {r_bif}", fontsize=8, color=INK_SOFT, ha=ha, va="center")

ax.set_title("bifurcation-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(GROWTH_RATE, fontsize=10, color=INK)
ax.set_ylabel(POPULATION, fontsize=10, color=INK)
ax.set_xlim(df[GROWTH_RATE].min(), df[GROWTH_RATE].max())
ax.set_ylim(0, 1.12)
ax.set_yticks(np.linspace(0, 1, 6))
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
