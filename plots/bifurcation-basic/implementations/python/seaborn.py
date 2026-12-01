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
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
STABLE_END = 3.0  # logistic map: the fixed point loses stability, period doubling starts
CHAOS_START = 3.57  # accumulation point where the cascade runs into chaos
BIFURCATIONS = {"Period-2": 3.0, "Period-4": 3.449, "Period-8": 3.544}  # known period-doubling points

# Columns: set these to your table's column names
PARAMETER = "Growth Rate (r)"  # role: parameter
STATE = "Steady-State Population (x)"  # role: state
REGIME = "Regime"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("orbit.csv")
# Logistic map x(n+1) = r * x(n) * (1 - x(n)): discard 300 transient steps, keep the next 200.
r_values = np.linspace(2.5, 4.0, 5000)
transient = 300
n_plot = 200

r_all = np.empty(len(r_values) * n_plot)
x_all = np.empty(len(r_values) * n_plot)

idx = 0
for r in r_values:
    x = 0.5
    for _ in range(transient):
        x = r * x * (1.0 - x)
    for _ in range(n_plot):
        x = r * x * (1.0 - x)
        r_all[idx] = r
        x_all[idx] = x
        idx += 1

# Classify the route to chaos for color storytelling.
regime = np.where(r_all < STABLE_END, "Stable", np.where(r_all < CHAOS_START, "Period-Doubling", "Chaos"))

df = pd.DataFrame({PARAMETER: r_all, STATE: x_all, REGIME: regime})

# Plot
# Imprint palette — semantic mapping: stable→brand green (calm), chaos→matte red
# (semantic anchor for the extreme/disordered regime), period-doubling→blue between.
palette = {
    "Stable": IMPRINT_PALETTE[0],  # Imprint position 1 (brand) — first series
    "Period-Doubling": IMPRINT_PALETTE[2],  # Imprint position 3 (blue)
    "Chaos": IMPRINT_PALETTE[4],  # Imprint position 5 (matte red, semantic: chaotic/extreme)
}
regime_order = ["Stable", "Period-Doubling", "Chaos"]

# JointGrid with a marginal KDE — a distinctive seaborn feature that reveals the
# density structure of each regime alongside the bifurcation cascade.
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

g = sns.JointGrid(data=df, x=PARAMETER, y=STATE, ratio=8, space=0.06, marginal_ticks=False)
g.figure.set_size_inches(8, 4.5)  # × dpi 400 → 3200 × 1800 px
g.figure.set_dpi(400)
g.figure.set_facecolor(PAGE_BG)

ax = g.ax_joint
ax.set_facecolor(PAGE_BG)
g.ax_marg_y.set_facecolor(PAGE_BG)

# Main plot: density-aware scatter per regime. The stable branch has few unique
# points per r → larger markers; the chaotic fan is dense → tiny markers + alpha.
for regime_name, marker_s, marker_alpha in [("Stable", 2.0, 0.85), ("Period-Doubling", 0.5, 0.55), ("Chaos", 0.5, 0.5)]:
    subset = df[df[REGIME] == regime_name]
    sns.scatterplot(
        data=subset,
        x=PARAMETER,
        y=STATE,
        color=palette[regime_name],
        s=marker_s,
        alpha=marker_alpha,
        linewidth=0,
        edgecolor="none",
        ax=ax,
        rasterized=True,
        legend=False,
    )

# Marginal KDE on the y-axis: per-regime density of steady-state values.
for regime_name in regime_order:
    subset = df[df[REGIME] == regime_name]
    sns.kdeplot(
        y=subset[STATE], color=palette[regime_name], fill=True, alpha=0.22, linewidth=1.5, ax=g.ax_marg_y, clip=(0, 1)
    )

# Remove the x-marginal — uniform r sampling adds no density insight.
g.ax_marg_x.set_visible(False)

# Annotate key period-doubling bifurcation points. Labels sit in the empty upper
# band and are spread horizontally (Period-2/4 share the gap before r≈3.45, Period-8
# to the right) so no two label boxes intersect and none collide with the legend.
label_x = {"Period-2": (3.02, "left"), "Period-4": (3.43, "right"), "Period-8": (3.60, "left")}
bifurcation_points = [(r_bif, f"{name}\nr ≈ {r_bif}", *label_x[name]) for name, r_bif in BIFURCATIONS.items()]

for r_bif, label, x_text, ha in bifurcation_points:
    y_text = 0.96
    ax.axvline(r_bif, color=INK, linewidth=0.8, linestyle="--", alpha=0.3)
    ax.annotate(
        label,
        xy=(r_bif, y_text),
        xytext=(x_text, y_text),
        fontsize=9,
        color=INK_SOFT,
        ha=ha,
        va="center",
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "lw": 0.8},
    )

# Style
ax.set_title("bifurcation-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(PARAMETER, fontsize=10, color=INK)
ax.set_ylabel(STATE, fontsize=10, color=INK)
ax.set_xlim(df[PARAMETER].min(), df[PARAMETER].max())
ax.set_ylim(0, 1)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax)
sns.despine(ax=g.ax_marg_y, bottom=True, left=True)

# Legend with readable marker proxies (the scatter markers themselves are sub-pixel).
handles = [
    Line2D(
        [0],
        [0],
        marker="o",
        linestyle="",
        markersize=7,
        markerfacecolor=palette[name],
        markeredgecolor="none",
        label=name,
    )
    for name in regime_order
]
legend = ax.legend(handles=handles, title=REGIME, loc="upper left", fontsize=8, title_fontsize=9, framealpha=0.9)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
