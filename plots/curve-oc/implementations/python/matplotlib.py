""" anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os
from math import comb

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
RISK_RED = "#AE3030"  # semantic anchor: consumer's risk is the bad outcome

# Constants
AQL = 0.02  # acceptable quality level: lots this good should be accepted
LTPD = 0.10  # lot tolerance percent defective: lots this bad should be rejected

# Columns: set these to your table's column names
FRACTION = "Fraction Defective (p)"  # role: fraction_defective
ACCEPT = "Probability of Acceptance P(accept)"  # role: probability_acceptance
PLAN = "Sampling plan"  # role: sample_plan

# Data: replace this block with your own table, for example df = pd.read_csv("oc_curves.csv")
fraction_grid = np.linspace(0, 0.15, 300)
sampling_plans = [(50, 1), (80, 2), (100, 2)]  # (sample size n, acceptance number c)
frames = []
for n, c in sampling_plans:
    prob_accept = sum(comb(n, k) * fraction_grid**k * (1 - fraction_grid) ** (n - k) for k in range(c + 1))
    frames.append(pd.DataFrame({FRACTION: fraction_grid, ACCEPT: prob_accept, PLAN: f"n={n}, c={c}"}))
df = pd.concat(frames, ignore_index=True)

# Plot — 3200 × 1800 px canvas (landscape 16:9)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for i, (plan, rows) in enumerate(df.groupby(PLAN, sort=False)):
    ax.plot(rows[FRACTION], rows[ACCEPT], linewidth=2.5, color=IMPRINT_PALETTE[i], label=plan)

# Risk marks refer to the first plan's curve
first = df[df[PLAN] == df[PLAN].iloc[0]]
x_first = first[FRACTION].to_numpy()
y_first = first[ACCEPT].to_numpy()
green = IMPRINT_PALETTE[0]

# Producer's risk (α): probability of rejecting an acceptable lot — shade above curve up to AQL
aql_mask = x_first <= AQL
ax.fill_between(x_first[aql_mask], y_first[aql_mask], 1.0, alpha=0.25, color=green, label="Producer's risk (α)")

# Consumer's risk (β): probability of accepting a bad lot
ltpd_mask = x_first >= LTPD
ax.fill_between(x_first[ltpd_mask], 0, y_first[ltpd_mask], alpha=0.40, color=RISK_RED, label="Consumer's risk (β)")

# AQL and LTPD reference lines, named at the top (x in data, y in axes fraction)
for x_ref, name in ((AQL, "AQL"), (LTPD, "LTPD")):
    ax.axvline(x=x_ref, color=INK_MUTED, linestyle="--", linewidth=1.2, alpha=0.8)
    ax.annotate(
        name,
        xy=(x_ref, 0.925),
        xycoords=("data", "axes fraction"),
        xytext=(3, 0),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=INK_SOFT,
        ha="left",
        va="top",
    )

# Producer's risk annotation at AQL for the first plan
pa_at_aql = np.interp(AQL, x_first, y_first)
ax.plot(AQL, pa_at_aql, "o", color=green, markersize=6, zorder=5)
ax.annotate(
    f"α = {1 - pa_at_aql:.2f}",
    xy=(AQL, pa_at_aql),
    xytext=(52, -24),
    textcoords="offset points",
    fontsize=8,
    color=green,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": green, "lw": 1.2},
)

# Consumer's risk annotation at LTPD for the first plan
pa_at_ltpd = np.interp(LTPD, x_first, y_first)
ax.plot(LTPD, pa_at_ltpd, "o", color=RISK_RED, markersize=6, zorder=5)
ax.annotate(
    f"β = {pa_at_ltpd:.2f}",
    xy=(LTPD, pa_at_ltpd),
    xytext=(32, 29),
    textcoords="offset points",
    fontsize=8,
    color=RISK_RED,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": RISK_RED, "lw": 1.2},
)

# Axis formatting — percentage labels
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0%}"))
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda y, _: f"{y:.0%}"))
ax.xaxis.set_major_locator(mticker.MultipleLocator(0.02))

# Title: 44 chars < 67, so default 12pt
title = "curve-oc · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(FRACTION, fontsize=10, color=INK)
ax.set_ylabel(ACCEPT, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

# Legend
leg = ax.legend(fontsize=8, frameon=True, loc="upper right")
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)

ax.set_xlim(df[FRACTION].min(), df[FRACTION].max())
ax.set_ylim(-0.02, 1.05)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Subtle y-axis grid
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

fig.subplots_adjust(left=0.12, right=0.97, top=0.93, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
